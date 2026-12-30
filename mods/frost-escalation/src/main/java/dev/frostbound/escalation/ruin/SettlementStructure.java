package dev.frostbound.escalation.ruin;

import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.mojang.datafixers.util.Either;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import dev.frostbound.escalation.FrostEscalation;
import it.unimi.dsi.fastutil.longs.Long2IntMap;
import it.unimi.dsi.fastutil.longs.Long2IntOpenHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Holder;
import net.minecraft.core.QuartPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.TagKey;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.CrossCollisionBlock;
import net.minecraft.world.level.block.FenceGateBlock;
import net.minecraft.world.level.block.SnowyDirtBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.WallBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureSet;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.minecraft.world.level.levelgen.structure.pieces.PiecesContainer;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePiecesBuilder;
import net.minecraft.world.level.levelgen.structure.pools.DimensionPadding;
import net.minecraft.world.level.levelgen.structure.pools.JigsawPlacement;
import net.minecraft.world.level.levelgen.structure.pools.StructureTemplatePool;
import net.minecraft.world.level.levelgen.structure.pools.alias.PoolAliasBinding;
import net.minecraft.world.level.levelgen.structure.pools.alias.PoolAliasLookup;
import net.minecraft.world.level.levelgen.structure.templatesystem.LiquidSettings;

/**
 * A jigsaw structure that looks at the ground first: dead villages, the raiders' fort (pillager outpost) and the
 * manor (woodland mansion). The vanilla jigsaw type builds on any slope, which these large rigid pieces cannot take.
 * Height is sampled on a 5x5 grid over a square of `radius` blocks around the centre. With `search` the start may leave
 * the middle of its chunk for the most level square within that many blocks: all of them need flat ground, and there is
 * little of it in one given spot. `least` is how many of a kind (see {@link LimitedPoolElement}) make it a settlement at
 * all: one hut alone is no village.
 */
public class SettlementStructure extends Structure {
    public static final MapCodec<SettlementStructure> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            settingsCodec(i),
            StructureTemplatePool.CODEC.fieldOf("start_pool").forGetter(s -> s.startPool),
            Codec.intRange(0, 20).fieldOf("size").forGetter(s -> s.size),
            Codec.intRange(1, 116).optionalFieldOf("max_distance_from_center", 80).forGetter(s -> s.reach),
            PoolAliasBinding.CODEC.listOf().optionalFieldOf("pool_aliases", List.of()).forGetter(s -> s.poolAliases),
            Codec.intRange(4, 80).fieldOf("radius").forGetter(s -> s.radius),
            Codec.intRange(0, 64).fieldOf("max_slope").forGetter(s -> s.maxSlope),
            Codec.intRange(0, 25).optionalFieldOf("max_wet", 0).forGetter(s -> s.maxWet),
            Codec.INT.optionalFieldOf("min_y", 60).forGetter(s -> s.minY),
            Codec.INT.optionalFieldOf("max_y", 160).forGetter(s -> s.maxY),
            Codec.intRange(0, 48).optionalFieldOf("search", 0).forGetter(s -> s.search),
            Codec.unboundedMap(Codec.STRING, Codec.intRange(1, 64)).optionalFieldOf("least", Map.of()).forGetter(s -> s.least),
            TagKey.codec(Registries.STRUCTURE_SET).optionalFieldOf("keep_away_from").forGetter(s -> s.keepAwayFrom)
    ).apply(i, SettlementStructure::new));

    private static final int SAMPLES = 5;
    /** How often a settlement that came out too small is put together again before the place stays empty. */
    private static final int TRIES = 4;
    /** Chunks between this and anything in `keep_away_from`. */
    private static final int ROOM = 8;
    /** Feature types of trees and boulders. */
    private static final TagKey<Feature<?>> KEPT_OUT = TagKey.create(Registries.FEATURE,
            ResourceLocation.fromNamespaceAndPath(FrostEscalation.MODID, "kept_out_of_settlements"));
    /** Blocks kept free of them around every building and street, and around a lone fort or manor. */
    private static final int CLEARING = 3;
    private static final int LONE_CLEARING = 10;
    /** The jigsaw every start piece carries in its middle; without it a piece would grow out of its corner, off the checked ground. */
    private static final ResourceLocation MIDDLE = ResourceLocation.fromNamespaceAndPath(FrostEscalation.MODID, "middle");

    private final Holder<StructureTemplatePool> startPool;
    private final int size;
    private final int reach;
    private final List<PoolAliasBinding> poolAliases;
    private final int radius;
    private final int maxSlope;
    private final int maxWet;
    private final int minY;
    private final int maxY;
    private final int search;
    private final Map<String, Integer> least;
    private final Optional<TagKey<StructureSet>> keepAwayFrom;

    public SettlementStructure(StructureSettings settings, Holder<StructureTemplatePool> startPool, int size, int reach,
                               List<PoolAliasBinding> poolAliases, int radius, int maxSlope, int maxWet, int minY, int maxY, int search,
                               Map<String, Integer> least, Optional<TagKey<StructureSet>> keepAwayFrom) {
        super(settings);
        this.startPool = startPool;
        this.size = size;
        this.reach = reach;
        this.poolAliases = poolAliases;
        this.radius = radius;
        this.maxSlope = maxSlope;
        this.maxWet = maxWet;
        this.minY = minY;
        this.maxY = maxY;
        this.search = search;
        this.least = least;
        this.keepAwayFrom = keepAwayFrom;
    }

    @Override
    public StructureType<?> type() {
        return ModStructures.SETTLEMENT.get();
    }

    @Override
    protected Optional<GenerationStub> findGenerationPoint(GenerationContext context) {
        return site(context).flatMap(pos -> {
            for (int i = 0; i < TRIES; i++) {
                Optional<GenerationStub> stub = JigsawPlacement.addPieces(context, startPool, Optional.of(MIDDLE), size, pos, false,
                        Optional.of(Heightmap.Types.WORLD_SURFACE_WG), reach, PoolAliasLookup.create(poolAliases, pos, context.seed()),
                        DimensionPadding.ZERO, LiquidSettings.IGNORE_WATERLOGGING);
                if (stub.isEmpty() || least.isEmpty()) return stub;
                StructurePiecesBuilder pieces = stub.get().getPiecesBuilder();
                Map<String, Integer> built = LimitedPoolElement.count(pieces.build().pieces());
                if (least.entrySet().stream().allMatch(l -> built.getOrDefault(l.getKey(), 0) >= l.getValue())) {
                    return Optional.of(new GenerationStub(stub.get().position(), Either.right(pieces)));
                }
            }
            return Optional.empty();
        });
    }

    /**
     * Underpins the buildings, then joins fences, panes and walls, turns the corners of stairs and whitens the ground under
     * drifts: templates know nothing of their neighbours. Each chunk also looks one block into those made before it.
     */
    @Override
    public void afterPlace(WorldGenLevel level, StructureManager structures, ChunkGenerator generator, RandomSource random,
                           BoundingBox box, ChunkPos chunk, PiecesContainer pieces) {
        for (StructurePiece piece : pieces.pieces()) {
            underpin(level, random, box, piece);
            BoundingBox room = piece.getBoundingBox().inflatedBy(1);  // fences of two lots may meet where two chunks do
            if (!room.intersects(box)) continue;
            for (int y = room.maxY(); y >= room.minY(); y--) {  // downwards: a wall is tall if the one above has its arms already
                for (BlockPos pos : BlockPos.betweenClosed(
                        Math.max(room.minX(), box.minX() - 1), y, Math.max(room.minZ(), box.minZ() - 1),
                        Math.min(room.maxX(), box.maxX() + 1), y, Math.min(room.maxZ(), box.maxZ() + 1))) {
                    BlockState state = level.getBlockState(pos);
                    if (!joins(state)) continue;
                    BlockState joined = Block.updateFromNeighbourShapes(state, level, pos);
                    if (joined == state) continue;
                    // A fence in the next chunk may carry snow by now, and the region would clear what the snow mod stores with it.
                    if (state.hasBlockEntity()) level.getChunk(pos).setBlockState(pos, joined, false);
                    else level.setBlock(pos, joined, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
                }
            }
        }
    }

    /**
     * Stone down to firm ground from everything a building would leave hanging over a cave mouth, a ravine or the edge of a
     * lake: the terrain is raised to its lowest layer, but the caves are cut after that. Streets follow the ground and need none.
     */
    private static void underpin(WorldGenLevel level, RandomSource random, BoundingBox box, StructurePiece piece) {
        if (!(piece instanceof PoolElementStructurePiece p) || p.getElement().getProjection() != StructureTemplatePool.Projection.RIGID) return;
        BoundingBox room = piece.getBoundingBox();
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (int x = Math.max(room.minX(), box.minX()); x <= Math.min(room.maxX(), box.maxX()); x++) {
            for (int z = Math.max(room.minZ(), box.minZ()); z <= Math.min(room.maxZ(), box.maxZ()); z++) {
                BlockState above = level.getBlockState(pos.set(x, room.minY(), z));
                if (above.canBeReplaced()) continue;
                for (int y = room.minY() - 1; y > level.getMinBuildHeight() && level.getBlockState(pos.setY(y)).canBeReplaced(); y--) {
                    int depth = room.minY() - y;
                    level.setBlock(pos, (depth == 1 && above.is(BlockTags.DIRT) ? Blocks.DIRT
                            : random.nextInt(4) >= depth ? Blocks.COBBLESTONE  // rough masonry that gives way to rock
                            : y < 0 ? Blocks.DEEPSLATE : Blocks.STONE).defaultBlockState(), Block.UPDATE_CLIENTS);
                }
            }
        }
    }

    private static boolean joins(BlockState state) {
        Block block = state.getBlock();
        return block instanceof CrossCollisionBlock || block instanceof WallBlock || block instanceof StairBlock
                || block instanceof FenceGateBlock || block instanceof SnowyDirtBlock;
    }

    /** The most level square that passes every check, the nearest to the middle of the chunk if there are several. */
    private Optional<BlockPos> site(GenerationContext context) {
        Long2IntMap heights = new Long2IntOpenHashMap();
        BlockPos middle = context.chunkPos().getMiddleBlockPosition(0);
        BlockPos best = null;
        int slope = maxSlope + 1;
        for (BlockPos step : BlockPos.spiralAround(BlockPos.ZERO, search / radius, Direction.EAST, Direction.SOUTH)) {
            BlockPos pos = middle.offset(step.multiply(radius));
            if (keepAwayFrom.isPresent() && RuinStructure.crowded(context, new ChunkPos(pos), keepAwayFrom.get(), ROOM)) continue;
            if (!context.validBiome().test(biome(context, pos.atY(height(context, heights, pos.getX(), pos.getZ()))))) continue;
            int here = slope(context, heights, pos.getX(), pos.getZ(), slope);
            if (here < slope && !RuinStructure.taken(context, new BoundingBox(pos).inflatedBy(reach))) {
                slope = here;
                best = pos;
            }
        }
        return Optional.ofNullable(best);
    }

    /** The difference in height over the square, or `limit` as soon as it reaches that or the square fails another check. */
    private int slope(GenerationContext context, Long2IntMap heights, int centreX, int centreZ, int limit) {
        int low = maxY;
        int high = minY;
        int wet = 0;
        for (int i = 0; i < SAMPLES; i++) {
            for (int j = 0; j < SAMPLES; j++) {
                int x = centreX - radius + i * 2 * radius / (SAMPLES - 1);
                int z = centreZ - radius + j * 2 * radius / (SAMPLES - 1);
                int top = height(context, heights, x, z);
                if (top < minY || top > maxY || isWater(context, x, z, top) && ++wet > maxWet) return limit;
                low = Math.min(low, top);
                high = Math.max(high, top);
                if (high - low >= limit) return limit;
            }
        }
        return high - low;
    }

    private static Holder<Biome> biome(GenerationContext context, BlockPos pos) {
        return context.biomeSource().getNoiseBiome(QuartPos.fromBlock(pos.getX()), QuartPos.fromBlock(pos.getY()),
                QuartPos.fromBlock(pos.getZ()), context.randomState().sampler());
    }

    private static int height(GenerationContext context, Long2IntMap known, int x, int z) {
        return known.computeIfAbsent(ChunkPos.asLong(x, z), k -> context.chunkGenerator().getFirstOccupiedHeight(x, z,
                Heightmap.Types.WORLD_SURFACE_WG, context.heightAccessor(), context.randomState()));
    }

    /** Open water never stands above sea level at this stage, so dry ground is not measured twice. */
    private static boolean isWater(GenerationContext context, int x, int z, int top) {
        return top < context.chunkGenerator().getSeaLevel() && top > context.chunkGenerator().getFirstOccupiedHeight(x, z,
                Heightmap.Types.OCEAN_FLOOR_WG, context.heightAccessor(), context.randomState());
    }

    /** Whether a generating tree or boulder should be left out: always beside a building, two times in three elsewhere in a settlement. */
    public static boolean cleared(WorldGenRegion region, Feature<?> feature, BlockPos pos, RandomSource random) {
        if (!BuiltInRegistries.FEATURE.wrapAsHolder(feature).is(KEPT_OUT)) return false;
        for (StructureStart start : region.getLevel().structureManager().forWorldGenRegion(region)
                .startsForStructure(new ChunkPos(pos), s -> s instanceof SettlementStructure)) {
            if (!start.getBoundingBox().intersects(pos.getX(), pos.getZ(), pos.getX(), pos.getZ())) continue;
            int room = ((SettlementStructure) start.getStructure()).size > 1 ? CLEARING : LONE_CLEARING;
            for (StructurePiece piece : start.getPieces()) {
                if (piece.getBoundingBox().intersects(pos.getX() - room, pos.getZ() - room, pos.getX() + room, pos.getZ() + room)) return true;
            }
            return random.nextInt(3) != 0;
        }
        return false;
    }
}
