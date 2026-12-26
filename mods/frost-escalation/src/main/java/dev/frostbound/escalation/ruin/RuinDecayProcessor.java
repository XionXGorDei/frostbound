package dev.frostbound.escalation.ruin;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import dev.frostbound.escalation.ModTags;
import dev.frostbound.escalation.block.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ChainBlock;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.SnowLayerBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.WeatheringCopper;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessor;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessorType;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo;
import net.neoforged.neoforge.common.Tags;

/**
 * Turns a clean ruin template into what is left of it at its distance tier. Works on the whole template at once, so
 * decay has shape: roofs cave in as holes with rubble below, wall tops crumble along a noise line, glass is knocked
 * out, copper oxidises, ice grows in from the floor (tier 3) and snow settles in open rooms and drifts against walls.
 * It also decides which containers are loot crates and how many salvage blocks stay.
 *
 * Template conventions: layer 0 is the floor/foundation at ground level; air inside buildings is explicit, the outside
 * is structure void so the terrain stays. A LootTable containing "{tier}" gets the tier number filled in.
 *
 * Everything is seeded from the world seed and the piece position, so each chunk the piece crosses sees the same ruin.
 */
public class RuinDecayProcessor extends StructureProcessor {
    public static final MapCodec<RuinDecayProcessor> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            Codec.STRING.fieldOf("kind").forGetter(p -> p.kind),
            Codec.intRange(1, 3).fieldOf("tier").forGetter(p -> p.tier)
    ).apply(i, RuinDecayProcessor::new));

    private static final String LOOT = "frostescalation:ruins/";
    private static final String TIER_TOKEN = "{tier}";

    // Per tier, index = tier - 1.
    private static final float[] ROT = {0.02f, 0.05f, 0.09f};
    private static final float[] GLASS_LOSS = {0.25f, 0.45f, 0.7f};
    private static final float[] ROOF_LOSS = {0.12f, 0.35f, 0.6f};
    private static final int[] EROSION = {1, 3, 5};
    private static final float[] CRACK = {0.15f, 0.35f, 0.55f};
    private static final int[][] CRATES = {{1, 3}, {3, 5}, {5, 8}};
    private static final int[][] SALVAGE = {{6, 12}, {12, 24}, {24, 48}};
    private static final int[] SNOW = {2, 4, 7};
    private static final float[] FLOOR_ICE = {0f, 0.15f, 0.35f};
    private static final float[] WALL_ICE = {0f, 0f, 0.25f};

    /** Ruins built of metal and machinery: nothing to crumble from the top. */
    private static final java.util.Set<String> UNERODED = java.util.Set.of("wagons", "pylon", "derrick", "icebreaker");

    private static final Map<Block, Block> CRACKED = Map.of(
            Blocks.STONE_BRICKS, Blocks.CRACKED_STONE_BRICKS,
            Blocks.DEEPSLATE_BRICKS, Blocks.CRACKED_DEEPSLATE_BRICKS,
            Blocks.DEEPSLATE_TILES, Blocks.CRACKED_DEEPSLATE_TILES,
            Blocks.POLISHED_BLACKSTONE_BRICKS, Blocks.CRACKED_POLISHED_BLACKSTONE_BRICKS,
            Blocks.NETHER_BRICKS, Blocks.CRACKED_NETHER_BRICKS);

    private final String kind;
    private final int tier;

    public RuinDecayProcessor(String kind, int tier) {
        this.kind = kind;
        this.tier = tier;
    }

    @Override
    protected StructureProcessorType<?> getType() {
        return ModStructures.RUIN_DECAY.get();
    }

    @Override
    public List<StructureBlockInfo> finalizeProcessing(ServerLevelAccessor level, BlockPos offset, BlockPos pos,
                                                       List<StructureBlockInfo> originals, List<StructureBlockInfo> processed,
                                                       StructurePlaceSettings settings) {
        if (processed.isEmpty() || originals.size() != processed.size()) return processed;
        Grid g = new Grid(originals, processed);
        long seed = level.getLevel().getSeed() * 31L + offset.asLong() * 0x9E3779B97F4A7C15L + kind.hashCode() * 17L + tier;
        RandomSource random = RandomSource.create(seed);
        int t = tier - 1;

        assignLoot(g, random, t);
        limitSalvage(g, random, t);
        collapseRoofs(g, random, ROOF_LOSS[t], 1.2 + 1.4 * t);
        if (!UNERODED.contains(kind)) erodeWalls(g, seed, EROSION[t]);
        rot(g, random, ROT[t], GLASS_LOSS[t]);
        age(g, random, t, seed);
        dropHangingChains(g);
        List<StructureBlockInfo> drifts = snow(g, level, settings, offset, seed, SNOW[t], t == 2 ? 0.3f : 0f, !kind.equals("icebreaker"));

        // Ships sit in water: no shape updates there, they would let the sea flow into the hull.
        if (!kind.equals("icebreaker")) settings.setKnownShape(false);

        List<StructureBlockInfo> out = new ArrayList<>(processed.size() + drifts.size());
        for (int i = 0; i < processed.size(); i++) {
            StructureBlockInfo info = processed.get(i);
            int c = g.cellOf[i];
            BlockState state = g.state[c];
            CompoundTag nbt = g.nbt[c];
            out.add(state == info.state() && nbt == info.nbt() ? info : new StructureBlockInfo(info.pos(), state, nbt));
        }
        out.addAll(drifts);
        return out;
    }

    /** Safes and special containers keep their table; of the plain barrels and chests a tier-sized share gets crate loot. */
    private void assignLoot(Grid g, RandomSource random, int t) {
        List<Integer> crates = new ArrayList<>();
        for (int c = 0; c < g.state.length; c++) {
            BlockState s = g.state[c];
            if (s == null || !s.hasBlockEntity()) continue;
            boolean safe = s.is(ModBlocks.RUIN_SAFE.get());
            if (!safe && !s.is(Blocks.BARREL) && !s.is(Blocks.CHEST)) continue;
            CompoundTag tag = g.nbt[c] == null ? new CompoundTag() : g.nbt[c].copy();
            String table = tag.getString("LootTable");
            if (!table.isEmpty()) {
                tag.putString("LootTable", table.replace(TIER_TOKEN, Integer.toString(tier)));
                g.nbt[c] = tag;
            } else if (safe) {
                tag.putString("LootTable", LOOT + "safe_t" + tier);
                g.nbt[c] = tag;
            } else {
                crates.add(c);
            }
        }
        Collections.shuffle(crates, new java.util.Random(random.nextLong()));
        int keep = Mth.randomBetweenInclusive(random, CRATES[t][0], CRATES[t][1]);
        for (int k = 0; k < crates.size(); k++) {
            int c = crates.get(k);
            CompoundTag tag = g.nbt[c] == null ? new CompoundTag() : g.nbt[c].copy();
            if (k < keep) tag.putString("LootTable", LOOT + "crate_t" + tier);
            g.nbt[c] = tag;
        }
    }

    /** Templates carry more salvage spots than any tier needs; the rest turn into plain rusty casing. */
    private void limitSalvage(Grid g, RandomSource random, int t) {
        List<Integer> salvage = new ArrayList<>();
        for (int c = 0; c < g.state.length; c++) {
            if (g.state[c] != null && g.state[c].is(ModTags.SALVAGE)) salvage.add(c);
        }
        Collections.shuffle(salvage, new java.util.Random(random.nextLong()));
        int keep = Mth.randomBetweenInclusive(random, SALVAGE[t][0], SALVAGE[t][1]);
        BlockState casing = ModBlocks.RUSTY_CASING.get().defaultBlockState();
        for (int k = keep; k < salvage.size(); k++) g.state[salvage.get(k)] = casing;
    }

    /**
     * A roof column is a thin run of blocks (at most 3) at the top of a column with air under it. Holes of random size
     * are punched until the tier's share of roof area is gone; some of the fallen blocks land on the floor below.
     */
    static void collapseRoofs(Grid g, RandomSource random, float loss, double spread) {
        int[] roofTop = new int[g.sx * g.sz];
        int[] roofBottom = new int[g.sx * g.sz];
        List<int[]> roofs = new ArrayList<>();
        for (int x = 0; x < g.sx; x++) {
            for (int z = 0; z < g.sz; z++) {
                int col = x + z * g.sx;
                roofTop[col] = -1;
                int top = g.top(x, z);
                if (top < 2) continue;
                int y = top;
                while (y >= 1 && g.solid(x, y, z)) y--;
                if (y < 1 || !g.air(x, y, z) || top - y > 3) continue;
                roofTop[col] = top;
                roofBottom[col] = y + 1;
                roofs.add(new int[] {x, z});
            }
        }
        if (roofs.isEmpty()) return;
        int target = Math.round(roofs.size() * loss);
        int removed = 0;
        for (int attempt = 0; attempt < 80 && removed < target; attempt++) {
            int[] centre = roofs.get(random.nextInt(roofs.size()));
            double radius = 1.3 + random.nextDouble() * spread;
            int r = Mth.ceil(radius + 1);
            for (int x = centre[0] - r; x <= centre[0] + r; x++) {
                for (int z = centre[1] - r; z <= centre[1] + r; z++) {
                    if (x < 0 || z < 0 || x >= g.sx || z >= g.sz) continue;
                    int col = x + z * g.sx;
                    if (roofTop[col] < 0) continue;
                    double d = Math.hypot(x - centre[0], z - centre[1]) + (random.nextDouble() - 0.5) * 1.2;
                    if (d > radius) continue;
                    BlockState fallen = null;
                    for (int y = roofBottom[col]; y <= roofTop[col]; y++) {
                        BlockState s = g.get(x, y, z);
                        if (s == null || isProtected(s)) continue;
                        if (fallen == null && !s.isAir()) fallen = s;
                        g.set(x, y, z, Blocks.AIR.defaultBlockState());
                    }
                    if (fallen != null && random.nextFloat() < 0.35f) dropRubble(g, x, roofBottom[col] - 1, z, fallen, random);
                    roofTop[col] = -1;
                    removed++;
                }
            }
        }
    }

    private static void dropRubble(Grid g, int x, int fromY, int z, BlockState fallen, RandomSource random) {
        for (int y = fromY; y >= 1; y--) {
            if (g.air(x, y, z) && g.solid(x, y - 1, z)) {
                g.set(x, y, z, fallen.rotate(Rotation.getRandom(random)));
                return;
            }
            if (!g.air(x, y, z)) return;
        }
    }

    /**
     * Masonry and timber walls lose their top along a smooth noise line, never below two blocks. Metal (wagons, tanks,
     * lattice towers, masts) does not crumble from the top; it rusts through instead (rot, holes).
     */
    static void erodeWalls(Grid g, long seed, int depth) {
        for (int x = 0; x < g.sx; x++) {
            for (int z = 0; z < g.sz; z++) {
                int top = g.top(x, z);
                if (top < 3 || isMetal(g.get(x, top, z))) continue;
                int y = top;
                while (y >= 1 && g.solid(x, y, z)) y--;
                int run = top - y;
                if (run < 3) continue;
                float n = noise(seed + 101, x, z, 3.5f);
                int bite = Math.min(run - 2, (int) (n * n * (depth + 1)));
                for (int i = 0; i < bite; i++) {
                    if (isProtected(g.get(x, top - i, z))) break;
                    g.set(x, top - i, z, Blocks.AIR.defaultBlockState());
                }
            }
        }
    }

    /** Scattered missing blocks and knocked-out glass. The floor layer stays whole. */
    static void rot(Grid g, RandomSource random, float loss, float glassLoss) {
        for (int y = 1; y < g.sy; y++) {
            for (int z = 0; z < g.sz; z++) {
                for (int x = 0; x < g.sx; x++) {
                    BlockState s = g.get(x, y, z);
                    if (s == null || s.isAir() || isProtected(s)) continue;
                    boolean glass = s.is(Tags.Blocks.GLASS_BLOCKS) || s.is(Tags.Blocks.GLASS_PANES);
                    if (random.nextFloat() < (glass ? glassLoss : loss)) g.set(x, y, z, Blocks.AIR.defaultBlockState());
                }
            }
        }
    }

    /** Cracked masonry, oxidised copper, and in the far tiers ice creeping in from the floor and up the walls. */
    private void age(Grid g, RandomSource random, int t, long seed) {
        BlockState packedIce = Blocks.PACKED_ICE.defaultBlockState();
        for (int y = 0; y < g.sy; y++) {
            for (int z = 0; z < g.sz; z++) {
                for (int x = 0; x < g.sx; x++) {
                    BlockState s = g.get(x, y, z);
                    if (s == null || s.isAir() || isProtected(s)) continue;
                    Block cracked = CRACKED.get(s.getBlock());
                    if (cracked != null && random.nextFloat() < CRACK[t]) s = cracked.defaultBlockState();
                    if (s.getBlock() instanceof WeatheringCopper) {
                        int stages = switch (t) {
                            case 0 -> random.nextFloat() < 0.7f ? 1 : 2;
                            case 1 -> random.nextFloat() < 0.6f ? 2 : 3;
                            default -> 3;
                        };
                        for (int i = 0; i < stages; i++) {
                            Optional<Block> next = WeatheringCopper.getNext(s.getBlock());
                            if (next.isEmpty()) break;
                            s = next.get().withPropertiesOf(s);
                        }
                    }
                    boolean full = Block.isShapeFullBlock(s.getCollisionShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO));
                    if (full && y == 0 && FLOOR_ICE[t] > 0 && g.air(x, 1, z)
                            && noise(seed + 211, x, z, 2.5f) > 1f - FLOOR_ICE[t]) {
                        s = packedIce;
                    } else if (full && y >= 1 && y <= 2 && WALL_ICE[t] > 0 && g.touchesAir(x, y, z)
                            && noise(seed + 307 + y * 7919L, x, z, 2f) > 1f - WALL_ICE[t]) {
                        s = packedIce;
                    }
                    g.set(x, y, z, s);
                }
            }
        }
    }

    /** Chains that hung from a fallen roof would float; let them go. */
    static void dropHangingChains(Grid g) {
        for (int y = g.sy - 2; y >= 1; y--) {
            for (int z = 0; z < g.sz; z++) {
                for (int x = 0; x < g.sx; x++) {
                    BlockState s = g.get(x, y, z);
                    if (s != null && s.is(Blocks.CHAIN) && s.getValue(ChainBlock.AXIS) == Direction.Axis.Y && g.air(x, y + 1, z)) {
                        g.set(x, y, z, Blocks.AIR.defaultBlockState());
                    }
                }
            }
        }
    }

    /**
     * Snow layers on floors that are open to the sky now, deeper further out, and drifts against the outside of walls.
     * Drifts go into structure void, so they look at the actual ground first, and only inside the chunk being placed
     * (the other chunks decide for themselves with the same noise). `indoors` is the share of roofed floor dusted with snow.
     */
    static List<StructureBlockInfo> snow(Grid g, ServerLevelAccessor level, StructurePlaceSettings settings, BlockPos offset,
                                         long seed, int max, float indoors, boolean drifting) {
        for (int x = 0; x < g.sx; x++) {
            for (int z = 0; z < g.sz; z++) {
                int floor = -1;
                for (int y = 1; y < g.sy; y++) {
                    if (g.air(x, y, z) && g.solid(x, y - 1, z) && sturdyTop(g.get(x, y - 1, z))) {
                        floor = y;
                        break;
                    }
                }
                if (floor < 0) continue;
                boolean open = true;
                for (int y = floor + 1; y < g.sy && open; y++) open = !g.solid(x, y, z);
                float n = noise(seed + 401, x, z, 3f);
                int layers = open ? 1 + (int) (n * max) : (n > 1f - indoors ? 1 : 0);
                if (layers > 0 && carriesSnow(g.get(x, floor - 1, z))) g.set(x, floor, z, snowLayers(layers));
            }
        }

        List<StructureBlockInfo> drifts = new ArrayList<>();
        if (!drifting || g.sy < 2) return drifts;
        BoundingBox box = settings.getBoundingBox();
        for (int x = 0; x < g.sx; x++) {
            for (int z = 0; z < g.sz; z++) {
                if (g.get(x, 1, z) != null) continue;
                if (!(g.solidAt(x + 1, 1, z) || g.solidAt(x - 1, 1, z) || g.solidAt(x, 1, z + 1) || g.solidAt(x, 1, z - 1))) continue;
                int layers = (int) (noise(seed + 503, x, z, 2.5f) * (max + 1));
                if (layers <= 0) continue;
                BlockPos world = StructureTemplate.calculateRelativePosition(settings, new BlockPos(x, 1, z)).offset(offset);
                if (box != null && !box.isInside(world)) continue;
                BlockState below = g.get(x, 0, z) != null ? g.get(x, 0, z) : level.getBlockState(world.below());
                if (!carriesSnow(below)) continue;
                BlockState here = level.getBlockState(world);
                if (here.is(Blocks.SNOW)) {
                    layers = Math.max(layers, here.getValue(SnowLayerBlock.LAYERS));
                } else if (!here.isAir() && !here.canBeReplaced()) {
                    continue;
                }
                drifts.add(new StructureBlockInfo(world, snowLayers(layers), null));
            }
        }
        return drifts;
    }

    static BlockState snowLayers(int layers) {
        if (layers >= 8) return Blocks.SNOW_BLOCK.defaultBlockState();
        return Blocks.SNOW.defaultBlockState().setValue(SnowLayerBlock.LAYERS, Math.max(1, layers));
    }

    private static boolean sturdyTop(BlockState state) {
        return state.isFaceSturdy(EmptyBlockGetter.INSTANCE, BlockPos.ZERO, Direction.UP) && !state.is(Blocks.SNOW);
    }

    private static boolean carriesSnow(BlockState state) {
        return sturdyTop(state) && !state.is(BlockTags.SNOW_LAYER_CANNOT_SURVIVE_ON);
    }

    private static boolean isMetal(BlockState state) {
        SoundType sound = state.getSoundType();
        return sound == SoundType.METAL || sound == SoundType.COPPER || sound == SoundType.CHAIN || sound == SoundType.ANVIL
                || sound == SoundType.COPPER_BULB || sound == SoundType.COPPER_GRATE;
    }

    static boolean isProtected(BlockState state) {
        return state != null && (state.hasBlockEntity() || state.is(ModTags.SALVAGE));
    }

    /** Smooth 2D value noise in 0..1. */
    static float noise(long seed, int x, int z, float scale) {
        float fx = x / scale;
        float fz = z / scale;
        int x0 = Mth.floor(fx);
        int z0 = Mth.floor(fz);
        float tx = (float) Mth.smoothstep(fx - x0);
        float tz = (float) Mth.smoothstep(fz - z0);
        float a = hash(seed, x0, z0);
        float b = hash(seed, x0 + 1, z0);
        float c = hash(seed, x0, z0 + 1);
        float d = hash(seed, x0 + 1, z0 + 1);
        return Mth.lerp(tz, Mth.lerp(tx, a, b), Mth.lerp(tx, c, d));
    }

    private static float hash(long seed, int x, int z) {
        long h = seed + x * 0x9E3779B97F4A7C15L + z * 0xC2B2AE3D27D4EB4FL;
        h = (h ^ (h >>> 30)) * 0xBF58476D1CE4E5B9L;
        h = (h ^ (h >>> 27)) * 0x94D049BB133111EBL;
        h ^= h >>> 31;
        return (h >>> 40) / (float) (1L << 24);
    }

    /** The template in its own coordinates, where block state properties line up with the axes. */
    static final class Grid {
        final int sx, sy, sz;
        /** null = structure void. */
        final BlockState[] state;
        final CompoundTag[] nbt;
        final int[] cellOf;

        Grid(List<StructureBlockInfo> originals, List<StructureBlockInfo> processed) {
            int mx = 0, my = 0, mz = 0;
            for (StructureBlockInfo info : originals) {
                mx = Math.max(mx, info.pos().getX());
                my = Math.max(my, info.pos().getY());
                mz = Math.max(mz, info.pos().getZ());
            }
            sx = mx + 1;
            sy = my + 1;
            sz = mz + 1;
            state = new BlockState[sx * sy * sz];
            nbt = new CompoundTag[state.length];
            cellOf = new int[processed.size()];
            for (int i = 0; i < processed.size(); i++) {
                BlockPos p = originals.get(i).pos();
                int c = idx(p.getX(), p.getY(), p.getZ());
                cellOf[i] = c;
                state[c] = processed.get(i).state();
                nbt[c] = processed.get(i).nbt();
            }
        }

        int idx(int x, int y, int z) {
            return (y * sz + z) * sx + x;
        }

        boolean in(int x, int y, int z) {
            return x >= 0 && y >= 0 && z >= 0 && x < sx && y < sy && z < sz;
        }

        BlockState get(int x, int y, int z) {
            return in(x, y, z) ? state[idx(x, y, z)] : null;
        }

        void set(int x, int y, int z, BlockState s) {
            state[idx(x, y, z)] = s;
        }

        boolean solid(int x, int y, int z) {
            BlockState s = get(x, y, z);
            return s != null && !s.isAir();
        }

        boolean air(int x, int y, int z) {
            BlockState s = get(x, y, z);
            return s != null && s.isAir();
        }

        /** Solid and not snow, for deciding where drifts lean. */
        boolean solidAt(int x, int y, int z) {
            BlockState s = get(x, y, z);
            return s != null && !s.isAir() && !s.is(Blocks.SNOW);
        }

        boolean touchesAir(int x, int y, int z) {
            for (Direction d : Direction.Plane.HORIZONTAL) {
                BlockState s = get(x + d.getStepX(), y, z + d.getStepZ());
                if (s == null || s.isAir()) return true;
            }
            return false;
        }

        int top(int x, int z) {
            for (int y = sy - 1; y >= 0; y--) if (solid(x, y, z)) return y;
            return -1;
        }
    }
}
