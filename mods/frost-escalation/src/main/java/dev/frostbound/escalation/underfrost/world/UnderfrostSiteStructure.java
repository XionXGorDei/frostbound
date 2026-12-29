package dev.frostbound.escalation.underfrost.world;

import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.underfrost.Underfrost;
import dev.frostbound.escalation.underfrost.UnderfrostFeatures;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.QuartPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.minecraft.world.level.levelgen.structure.pools.DimensionPadding;
import net.minecraft.world.level.levelgen.structure.pools.JigsawPlacement;
import net.minecraft.world.level.levelgen.structure.pools.StructureTemplatePool;
import net.minecraft.world.level.levelgen.structure.pools.alias.PoolAliasLookup;
import net.minecraft.world.level.levelgen.structure.templatesystem.LiquidSettings;

/**
 * A building of the Underfrost (fortress, bastion, cryo station, dragon bones): one template on dry, even enough ground.
 * The mountains are steep and the sea is nitrogen, so before anything is assembled the footprint is sampled (centre,
 * corners, edge midpoints): no fluid on top, no more than max_slope between the highest and lowest point, ground within
 * min_y..max_y. When the chunk's centre does not fit, spots up to `search` chunks around it are tried, nearest first,
 * so one candidate per grid cell is not wasted on a cliff. The template's floor layer then sits on the lowest point,
 * sunk by `sink` blocks.
 */
public class UnderfrostSiteStructure extends Structure {
    public static final MapCodec<UnderfrostSiteStructure> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            settingsCodec(i),
            StructureTemplatePool.CODEC.fieldOf("start_pool").forGetter(s -> s.startPool),
            Codec.intRange(1, 32).fieldOf("footprint").forGetter(s -> s.footprint),
            Codec.intRange(0, 64).optionalFieldOf("max_slope", 4).forGetter(s -> s.maxSlope),
            Codec.INT.optionalFieldOf("min_y", 50).forGetter(s -> s.minY),
            Codec.INT.optionalFieldOf("max_y", 160).forGetter(s -> s.maxY),
            Codec.intRange(0, 16).optionalFieldOf("sink", 0).forGetter(s -> s.sink),
            Codec.intRange(0, 3).optionalFieldOf("search", 2).forGetter(s -> s.search)
    ).apply(i, UnderfrostSiteStructure::new));

    /** Feature types that may not grow into a building (crystal pillars, geysers, boulders, springs...). */
    private static final TagKey<Feature<?>> KEPT_OUT = TagKey.create(Registries.FEATURE, FrostEscalation.id("kept_out_of_underfrost_buildings"));
    private static final int CLEARING = 3;

    private final Holder<StructureTemplatePool> startPool;
    private final int footprint;
    private final int maxSlope;
    private final int minY;
    private final int maxY;
    private final int sink;
    private final int search;

    public UnderfrostSiteStructure(StructureSettings settings, Holder<StructureTemplatePool> startPool, int footprint, int maxSlope,
                                   int minY, int maxY, int sink, int search) {
        super(settings);
        this.startPool = startPool;
        this.footprint = footprint;
        this.maxSlope = maxSlope;
        this.minY = minY;
        this.maxY = maxY;
        this.sink = sink;
        this.search = search;
    }

    @Override
    public StructureType<?> type() {
        return UnderfrostFeatures.SITE.get();
    }

    @Override
    protected Optional<GenerationStub> findGenerationPoint(GenerationContext context) {
        ChunkPos chunk = context.chunkPos();
        for (int ring = 0; ring <= search; ring++) {
            for (int cx = -ring; cx <= ring; cx++) {
                for (int cz = -ring; cz <= ring; cz++) {
                    if (Math.max(Math.abs(cx), Math.abs(cz)) != ring) continue;
                    Optional<GenerationStub> stub = tryAt(context, chunk.getMiddleBlockX() + cx * 16, chunk.getMiddleBlockZ() + cz * 16);
                    if (stub.isPresent()) return stub;
                }
            }
        }
        return Optional.empty();
    }

    private Optional<GenerationStub> tryAt(GenerationContext context, int x, int z) {
        ChunkGenerator generator = context.chunkGenerator();
        int lowest = Integer.MAX_VALUE;
        int highest = Integer.MIN_VALUE;
        for (int dx = -1; dx <= 1; dx++) {
            for (int dz = -1; dz <= 1; dz++) {
                int px = x + dx * footprint;
                int pz = z + dz * footprint;
                int top = generator.getFirstFreeHeight(px, pz, Heightmap.Types.WORLD_SURFACE_WG, context.heightAccessor(), context.randomState());
                int floor = generator.getFirstFreeHeight(px, pz, Heightmap.Types.OCEAN_FLOOR_WG, context.heightAccessor(), context.randomState());
                if (top != floor) return Optional.empty();
                lowest = Math.min(lowest, floor);
                highest = Math.max(highest, floor);
                if (highest - lowest > maxSlope) return Optional.empty();
            }
        }
        if (lowest < minY || lowest > maxY) return Optional.empty();
        Holder<Biome> biome = generator.getBiomeSource().getNoiseBiome(QuartPos.fromBlock(x), QuartPos.fromBlock(lowest),
                QuartPos.fromBlock(z), context.randomState().sampler());
        if (!context.validBiome().test(biome)) return Optional.empty();
        return JigsawPlacement.addPieces(context, startPool, Optional.empty(), 1, new BlockPos(x, lowest - sink, z), false,
                Optional.empty(), 80, PoolAliasLookup.EMPTY, DimensionPadding.ZERO, LiquidSettings.IGNORE_WATERLOGGING);
    }

    /** Decorations are placed after structures: without this, crystal pillars would grow through a fortress courtyard. */
    public static boolean cleared(WorldGenRegion region, Feature<?> feature, BlockPos pos) {
        if (region.getLevel().dimension() != Underfrost.LEVEL || !BuiltInRegistries.FEATURE.wrapAsHolder(feature).is(KEPT_OUT)) return false;
        for (StructureStart start : region.getLevel().structureManager().forWorldGenRegion(region)
                .startsForStructure(new ChunkPos(pos), s -> s instanceof UnderfrostSiteStructure)) {
            if (start.getBoundingBox().inflatedBy(CLEARING).intersects(pos.getX(), pos.getZ(), pos.getX(), pos.getZ())) return true;
        }
        return false;
    }
}
