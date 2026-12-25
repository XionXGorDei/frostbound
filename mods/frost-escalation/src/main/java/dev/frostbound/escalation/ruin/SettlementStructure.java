package dev.frostbound.escalation.ruin;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.tags.TagKey;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureSet;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.minecraft.world.level.levelgen.structure.pools.DimensionPadding;
import net.minecraft.world.level.levelgen.structure.pools.JigsawPlacement;
import net.minecraft.world.level.levelgen.structure.pools.StructureTemplatePool;
import net.minecraft.world.level.levelgen.structure.pools.alias.PoolAliasBinding;
import net.minecraft.world.level.levelgen.structure.pools.alias.PoolAliasLookup;
import net.minecraft.world.level.levelgen.structure.templatesystem.LiquidSettings;

/**
 * A jigsaw structure that looks at the ground first: dead villages, the raiders' fort (pillager outpost) and the
 * manor (woodland mansion). The vanilla jigsaw type builds on any slope, which these large rigid pieces cannot take.
 * Height is sampled on a 5x5 grid over a square of `radius` blocks around the centre.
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
            TagKey.codec(Registries.STRUCTURE_SET).optionalFieldOf("keep_away_from").forGetter(s -> s.keepAwayFrom)
    ).apply(i, SettlementStructure::new));

    private static final int SAMPLES = 5;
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
    private final Optional<TagKey<StructureSet>> keepAwayFrom;

    public SettlementStructure(StructureSettings settings, Holder<StructureTemplatePool> startPool, int size, int reach,
                               List<PoolAliasBinding> poolAliases, int radius, int maxSlope, int maxWet, int minY, int maxY,
                               Optional<TagKey<StructureSet>> keepAwayFrom) {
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
        this.keepAwayFrom = keepAwayFrom;
    }

    @Override
    public StructureType<?> type() {
        return ModStructures.SETTLEMENT.get();
    }

    @Override
    protected Optional<GenerationStub> findGenerationPoint(GenerationContext context) {
        ChunkPos chunk = context.chunkPos();
        if (keepAwayFrom.isPresent() && RuinStructure.crowded(context, chunk, keepAwayFrom.get(), ROOM)) return Optional.empty();
        BlockPos pos = new BlockPos(chunk.getMiddleBlockX(), 0, chunk.getMiddleBlockZ());
        if (!fits(context, pos.getX(), pos.getZ())) return Optional.empty();
        return JigsawPlacement.addPieces(context, startPool, Optional.of(MIDDLE), size, pos, false,
                Optional.of(Heightmap.Types.WORLD_SURFACE_WG), reach, PoolAliasLookup.create(poolAliases, pos, context.seed()),
                DimensionPadding.ZERO, LiquidSettings.IGNORE_WATERLOGGING);
    }

    private boolean fits(GenerationContext context, int centreX, int centreZ) {
        int low = Integer.MAX_VALUE;
        int high = Integer.MIN_VALUE;
        int wet = 0;
        for (int i = 0; i < SAMPLES; i++) {
            for (int j = 0; j < SAMPLES; j++) {
                int x = centreX - radius + i * 2 * radius / (SAMPLES - 1);
                int z = centreZ - radius + j * 2 * radius / (SAMPLES - 1);
                int top = height(context, x, z, Heightmap.Types.WORLD_SURFACE_WG);
                if (top > height(context, x, z, Heightmap.Types.OCEAN_FLOOR_WG) && ++wet > maxWet) return false;
                low = Math.min(low, top);
                high = Math.max(high, top);
                if (high - low > maxSlope) return false;
            }
        }
        return low >= minY && high <= maxY;
    }

    private static int height(GenerationContext context, int x, int z, Heightmap.Types type) {
        return context.chunkGenerator().getFirstOccupiedHeight(x, z, type, context.heightAccessor(), context.randomState());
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
