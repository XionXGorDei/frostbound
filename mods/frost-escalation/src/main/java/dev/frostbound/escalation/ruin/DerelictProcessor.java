package dev.frostbound.escalation.ruin;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import dev.frostbound.escalation.ruin.RuinDecayProcessor.Grid;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessor;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessorType;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo;
import net.neoforged.neoforge.common.Tags;

/**
 * What happened to a house after its people were gone. The same clean template comes out snowed in, burnt down or
 * boarded up, depending on the {@link Wear} in the processor list (tools/structures_datagen.py keeps those). Shares the
 * template conventions and the collapse, erosion and snow passes with {@link RuinDecayProcessor}.
 *
 * `fate` replaces "{fate}" in the containers' LootTables. An `intact` house has its people still: nothing falls down in it, not
 * even what the game would drop while a chunk is being made, such as crops, which have no light yet, and beds that reach into
 * a chunk without their other half.
 */
public class DerelictProcessor extends StructureProcessor {
    /** Shares are 0..1 of what each pass could touch; erosion and snow are depths (blocks, snow layers). */
    public record Wear(float roof, double holes, int erosion, float rot, float glass, float charring, float ice, int snow,
                       float roofSnow, float indoorSnow, float cobwebs, float boards, float loot) {
        public static final MapCodec<Wear> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
                share("roof").forGetter(Wear::roof),
                Codec.DOUBLE.optionalFieldOf("holes", 2.0).forGetter(Wear::holes),
                Codec.intRange(0, 16).optionalFieldOf("erosion", 0).forGetter(Wear::erosion),
                share("rot").forGetter(Wear::rot),
                share("glass").forGetter(Wear::glass),
                share("charring").forGetter(Wear::charring),
                share("ice").forGetter(Wear::ice),
                Codec.intRange(0, 8).optionalFieldOf("snow", 3).forGetter(Wear::snow),
                share("roof_snow").forGetter(Wear::roofSnow),
                share("indoor_snow").forGetter(Wear::indoorSnow),
                share("cobwebs").forGetter(Wear::cobwebs),
                share("boards").forGetter(Wear::boards),
                Codec.floatRange(0f, 1f).optionalFieldOf("loot", 1f).forGetter(Wear::loot)
        ).apply(i, Wear::new));

        private static MapCodec<Float> share(String name) {
            return Codec.floatRange(0f, 1f).optionalFieldOf(name, 0f);
        }
    }

    public static final MapCodec<DerelictProcessor> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            Codec.STRING.fieldOf("fate").forGetter(p -> p.fate),
            Codec.BOOL.optionalFieldOf("intact", false).forGetter(p -> p.intact),
            Wear.CODEC.forGetter(p -> p.wear)
    ).apply(i, DerelictProcessor::new));

    private static final String FATE_TOKEN = "{fate}";
    private static final BlockState AIR = Blocks.AIR.defaultBlockState();

    private final String fate;
    private final boolean intact;
    private final Wear wear;

    public DerelictProcessor(String fate, boolean intact, Wear wear) {
        this.fate = fate;
        this.intact = intact;
        this.wear = wear;
    }

    @Override
    protected StructureProcessorType<?> getType() {
        return ModStructures.DERELICT.get();
    }

    @Override
    public List<StructureBlockInfo> finalizeProcessing(ServerLevelAccessor level, BlockPos offset, BlockPos pos,
                                                       List<StructureBlockInfo> originals, List<StructureBlockInfo> processed,
                                                       StructurePlaceSettings settings) {
        if (processed.isEmpty() || originals.size() != processed.size()) return processed;
        Grid g = new Grid(originals, processed);
        long seed = level.getLevel().getSeed() * 31L + offset.asLong() * 0x9E3779B97F4A7C15L + fate.hashCode() * 17L;
        RandomSource random = RandomSource.create(seed);

        loot(g, random);
        board(g, random);
        RuinDecayProcessor.collapseRoofs(g, random, wear.roof, wear.holes);
        if (wear.erosion > 0) RuinDecayProcessor.erodeWalls(g, seed, wear.erosion);
        RuinDecayProcessor.rot(g, random, wear.rot, wear.glass);
        scorch(g, random, seed);
        if (!intact) dropLoose(g);
        freeze(g, seed);
        if (!intact) RuinDecayProcessor.dropHangingChains(g);
        cobwebs(g, random);
        roofSnow(g, seed);
        List<StructureBlockInfo> drifts = RuinDecayProcessor.snow(g, level, settings, offset, seed, wear.snow, wear.indoorSnow, true);

        // Let torches, carpets, doors and the like drop off walls and floors that are gone.
        if (!intact) settings.setKnownShape(false);

        List<StructureBlockInfo> out = new ArrayList<>(processed.size() + drifts.size());
        for (int i = 0; i < processed.size(); i++) {
            int c = g.cellOf[i];
            CompoundTag nbt = g.state[c].hasBlockEntity() ? g.nbt[c] : null;
            out.add(new StructureBlockInfo(processed.get(i).pos(), g.state[c], nbt));
        }
        out.addAll(drifts);
        return out;
    }

    /** Emptied containers stay as furniture; the others keep their table. */
    private void loot(Grid g, RandomSource random) {
        for (int c = 0; c < g.state.length; c++) {
            if (g.nbt[c] == null || !g.nbt[c].contains("LootTable")) continue;
            CompoundTag tag = g.nbt[c].copy();
            if (random.nextFloat() < wear.loot) {
                tag.putString("LootTable", tag.getString("LootTable").replace(FATE_TOKEN, fate));
            } else {
                tag.remove("LootTable");
            }
            g.nbt[c] = tag;
        }
    }

    /** Windows nailed shut with odd planks. */
    private void board(Grid g, RandomSource random) {
        if (wear.boards <= 0) return;
        for (int c = 0; c < g.state.length; c++) {
            BlockState s = g.state[c];
            if (s == null || !s.is(Tags.Blocks.GLASS_PANES) || random.nextFloat() >= wear.boards) continue;
            g.state[c] = (random.nextFloat() < 0.3f ? Blocks.STRIPPED_OAK_WOOD : Blocks.OAK_PLANKS).defaultBlockState();
        }
    }

    /** Fire went through in patches: soft things are gone, timber is black. */
    private void scorch(Grid g, RandomSource random, long seed) {
        if (wear.charring <= 0) return;
        for (int y = 0; y < g.sy; y++) {
            for (int z = 0; z < g.sz; z++) {
                for (int x = 0; x < g.sx; x++) {
                    BlockState s = g.get(x, y, z);
                    if (s == null || s.isAir()) continue;
                    float n = RuinDecayProcessor.noise(seed + 601 + y / 3 * 7919L, x, z, 4f);
                    if (n < wear.charring + (random.nextFloat() - 0.5f) * 0.2f) g.set(x, y, z, charred(s, random));
                }
            }
        }
    }

    private static BlockState charred(BlockState s, RandomSource random) {
        if (s.is(BlockTags.WOOL) || s.is(BlockTags.WOOL_CARPETS) || s.is(BlockTags.BEDS) || s.is(Blocks.HAY_BLOCK)
                || s.is(Blocks.BOOKSHELF) || s.getBlock() instanceof DoorBlock || s.is(BlockTags.WOODEN_TRAPDOORS)) return AIR;
        float roll = random.nextFloat();
        if (s.is(BlockTags.LOGS)) return (roll < 0.35f ? Blocks.BASALT : Blocks.STRIPPED_DARK_OAK_LOG).withPropertiesOf(s);
        if (s.is(BlockTags.PLANKS)) {
            return (roll < 0.2f ? Blocks.BLACK_TERRACOTTA : roll < 0.55f ? Blocks.BLACKSTONE : Blocks.DARK_OAK_PLANKS).defaultBlockState();
        }
        if (s.is(BlockTags.WOODEN_STAIRS)) return (roll < 0.5f ? Blocks.BLACKSTONE_STAIRS : Blocks.DARK_OAK_STAIRS).withPropertiesOf(s);
        if (s.is(BlockTags.WOODEN_SLABS)) return (roll < 0.5f ? Blocks.BLACKSTONE_SLAB : Blocks.DARK_OAK_SLAB).withPropertiesOf(s);
        if (s.is(BlockTags.WOODEN_FENCES)) return Blocks.DARK_OAK_FENCE.withPropertiesOf(s);
        return s;
    }

    /** Whatever no longer touches anything that stands on the ground, corners included, has fallen down. */
    private static void dropLoose(Grid g) {
        boolean[] held = new boolean[g.state.length];
        ArrayDeque<BlockPos> queue = new ArrayDeque<>();
        for (int y = 0; y <= 1; y++) for (int z = 0; z < g.sz; z++) for (int x = 0; x < g.sx; x++) hold(g, held, queue, x, y, z);
        while (!queue.isEmpty()) {
            BlockPos p = queue.poll();
            for (BlockPos n : BlockPos.betweenClosed(p.offset(-1, -1, -1), p.offset(1, 1, 1))) hold(g, held, queue, n.getX(), n.getY(), n.getZ());
        }
        for (int c = 0; c < held.length; c++) if (!held[c] && g.state[c] != null) g.state[c] = AIR;
    }

    private static void hold(Grid g, boolean[] held, ArrayDeque<BlockPos> queue, int x, int y, int z) {
        BlockState s = g.get(x, y, z);
        if (s == null || s.isAir() || held[g.idx(x, y, z)]) return;
        held[g.idx(x, y, z)] = true;
        queue.add(new BlockPos(x, y, z));
    }

    /** Ice over the floors and up the walls, thinner with height. */
    private void freeze(Grid g, long seed) {
        if (wear.ice <= 0) return;
        BlockState ice = Blocks.PACKED_ICE.defaultBlockState();
        BlockState blue = Blocks.BLUE_ICE.defaultBlockState();
        for (int y = 0; y < g.sy; y++) {
            float share = wear.ice * (1f - y / (g.sy + 2f));
            for (int z = 0; z < g.sz; z++) {
                for (int x = 0; x < g.sx; x++) {
                    BlockState s = g.get(x, y, z);
                    if (s == null || s.isAir() || RuinDecayProcessor.isProtected(s)) continue;
                    if (!Block.isShapeFullBlock(s.getCollisionShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO))) continue;
                    if (!g.air(x, y + 1, z) && !g.touchesAir(x, y, z)) continue;
                    float n = RuinDecayProcessor.noise(seed + 211 + y / 2 * 7919L, x, z, 2.6f);
                    if (n > 1f - share) g.set(x, y, z, n > 1f - share * 0.25f ? blue : ice);
                }
            }
        }
    }

    /** Webs under ceilings, in the corners. */
    private void cobwebs(Grid g, RandomSource random) {
        if (wear.cobwebs <= 0) return;
        for (int y = 1; y < g.sy - 1; y++) {
            for (int z = 0; z < g.sz; z++) {
                for (int x = 0; x < g.sx; x++) {
                    if (!g.air(x, y, z) || !g.solid(x, y + 1, z)) continue;
                    int walls = 0;
                    for (Direction d : Direction.Plane.HORIZONTAL) if (g.solid(x + d.getStepX(), y, z + d.getStepZ())) walls++;
                    if (walls >= 2 && random.nextFloat() < wear.cobwebs) g.set(x, y, z, Blocks.COBWEB.defaultBlockState());
                }
            }
        }
    }

    /** Snow sheets on the roofs: stairs and slabs at the top of a column disappear under it in patches. */
    private void roofSnow(Grid g, long seed) {
        if (wear.roofSnow <= 0) return;
        for (int x = 0; x < g.sx; x++) {
            for (int z = 0; z < g.sz; z++) {
                int top = g.top(x, z);
                if (top < 3) continue;
                Block block = g.get(x, top, z).getBlock();
                if ((block instanceof StairBlock || block instanceof SlabBlock)
                        && RuinDecayProcessor.noise(seed + 701, x, z, 3f) > 1f - wear.roofSnow) {
                    g.set(x, top, z, Blocks.SNOW_BLOCK.defaultBlockState());
                }
            }
        }
    }
}
