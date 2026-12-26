package dev.frostbound.escalation.ruin;

import java.util.Optional;
import java.util.function.BiPredicate;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.QuartPos;
import net.minecraft.core.SectionPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.LevelHeightAccessor;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.RandomState;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureSet;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePiecesBuilder;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.minecraft.world.level.levelgen.structure.pools.DimensionPadding;
import net.minecraft.world.level.levelgen.structure.pools.JigsawPlacement;
import net.minecraft.world.level.levelgen.structure.pools.StructureTemplatePool;
import net.minecraft.world.level.levelgen.structure.pools.alias.PoolAliasLookup;
import net.minecraft.world.level.levelgen.structure.templatesystem.LiquidSettings;

/**
 * An old-world ruin: one kind at one distance tier. Checks that the spot fits: the tier's distance band from the world
 * centre, an optional extra chance, the biome, how uneven the ground is across the footprint, no water (or, for ships,
 * enough sea), and the altitude.
 */
public class RuinStructure extends Structure {
    public static final MapCodec<RuinStructure> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            settingsCodec(i),
            StructureTemplatePool.CODEC.fieldOf("start_pool").forGetter(s -> s.startPool),
            Codec.intRange(0, 7).optionalFieldOf("size", 1).forGetter(s -> s.size),
            Codec.STRING.fieldOf("kind").forGetter(s -> s.kind),
            Codec.intRange(1, 3).fieldOf("tier").forGetter(s -> s.tier),
            Codec.intRange(1, 32).fieldOf("footprint").forGetter(s -> s.footprint),
            Codec.intRange(0, 64).optionalFieldOf("max_slope", 3).forGetter(s -> s.maxSlope),
            Codec.INT.optionalFieldOf("min_y", 60).forGetter(s -> s.minY),
            Codec.INT.optionalFieldOf("max_y", 140).forGetter(s -> s.maxY),
            Surface.CODEC.optionalFieldOf("surface", Surface.LAND).forGetter(s -> s.surface),
            Codec.floatRange(0f, 1f).optionalFieldOf("chance", 1f).forGetter(s -> s.chance),
            Codec.floatRange(0f, 1f).optionalFieldOf("density", 1f).forGetter(s -> s.density),
            Codec.intRange(-16, 16).optionalFieldOf("start_offset", 0).forGetter(s -> s.startOffset)
    ).apply(i, RuinStructure::new));

    private static final TagKey<StructureSet> KEEP_AWAY_FROM = TagKey.create(Registries.STRUCTURE_SET,
            ResourceLocation.fromNamespaceAndPath(FrostEscalation.MODID, "ruins_keep_away_from"));
    private static final int ROOM = 5;
    /** What other mods build on open ground. The largest of it reaches this many blocks from its chunk. */
    private static final TagKey<StructureSet> OTHER_MODS = TagKey.create(Registries.STRUCTURE_SET,
            ResourceLocation.fromNamespaceAndPath(FrostEscalation.MODID, "other_mods"));
    private static final int OTHER_MODS_REACH = 128;
    /** Blocks between that and anything of ours. */
    private static final int GAP = 16;

    /** Set by /frost ruins place: skip every site check and place right here. */
    public static final ThreadLocal<Boolean> FORCE = ThreadLocal.withInitial(() -> false);

    private final Holder<StructureTemplatePool> startPool;
    private final int size;
    private final String kind;
    private final int tier;
    private final int footprint;
    private final int maxSlope;
    private final int minY;
    private final int maxY;
    private final Surface surface;
    private final float chance;
    private final float density;
    private final int startOffset;

    public RuinStructure(StructureSettings settings, Holder<StructureTemplatePool> startPool, int size, String kind, int tier,
                         int footprint, int maxSlope, int minY, int maxY, Surface surface, float chance, float density, int startOffset) {
        super(settings);
        this.startPool = startPool;
        this.size = size;
        this.kind = kind;
        this.tier = tier;
        this.footprint = footprint;
        this.maxSlope = maxSlope;
        this.minY = minY;
        this.maxY = maxY;
        this.surface = surface;
        this.chance = chance;
        this.density = density;
        this.startOffset = startOffset;
    }

    public String kind() {
        return kind;
    }

    public int tier() {
        return tier;
    }

    public boolean isAtSea() {
        return surface == Surface.SEA;
    }

    @Override
    public StructureType<?> type() {
        return ModStructures.RUIN.get();
    }

    @Override
    protected Optional<GenerationStub> findGenerationPoint(GenerationContext context) {
        Result result = evaluate(context);
        return result.verdict() == Verdict.OK ? result.stub() : Optional.empty();
    }

    /** Why a spot was taken or turned down; /frost ruins survey counts these. */
    public enum Verdict { OK, BAND, DENSITY, CHANCE, CROWDED, NO_PIECE, BIOME, WATER, SLOPE, ALTITUDE }

    /** biome: where the start piece landed, when the check got that far (null before). */
    public record Result(Verdict verdict, Optional<GenerationStub> stub, Holder<Biome> biome) {
        static Result no(Verdict verdict) {
            return new Result(verdict, Optional.empty(), null);
        }
    }

    /**
     * The checks in order of cost: distance band, extra chance, assembling the start piece, biome under its centre,
     * then height samples over its real footprint (corners, edge midpoints, centre).
     */
    public Result evaluate(GenerationContext context) {
        ChunkPos chunk = context.chunkPos();
        int x = chunk.getMiddleBlockX();
        int z = chunk.getMiddleBlockZ();
        boolean forced = FORCE.get();
        if (!forced) {
            if (!RuinTiers.inBand(tier, x, z)) return Result.no(Verdict.BAND);
            if (!passesDensity(context.seed(), chunk)) return Result.no(Verdict.DENSITY);
            if (chance < 1f && context.random().nextFloat() >= chance) return Result.no(Verdict.CHANCE);
            if (crowded(context, chunk, KEEP_AWAY_FROM, ROOM)) return Result.no(Verdict.CROWDED);
        }
        Optional<GenerationStub> stub = JigsawPlacement.addPieces(context, startPool, Optional.empty(), size,
                new BlockPos(x, startOffset, z), false, Optional.of(Heightmap.Types.WORLD_SURFACE_WG), 80,
                PoolAliasLookup.EMPTY, DimensionPadding.ZERO, LiquidSettings.IGNORE_WATERLOGGING);
        if (stub.isEmpty()) return Result.no(Verdict.NO_PIECE);
        if (forced) return new Result(Verdict.OK, stub, null);
        BlockPos centre = stub.get().position();
        Holder<Biome> biome = context.chunkGenerator().getBiomeSource().getNoiseBiome(QuartPos.fromBlock(centre.getX()),
                QuartPos.fromBlock(centre.getY()), QuartPos.fromBlock(centre.getZ()), context.randomState().sampler());
        if (!context.validBiome().test(biome)) return new Result(Verdict.BIOME, Optional.empty(), biome);
        BoundingBox box = stub.get().getPiecesBuilder().getBoundingBox();
        Verdict site = site(context, box);
        if (site == Verdict.OK && taken(context, box)) site = Verdict.CROWDED;
        return new Result(site, site == Verdict.OK ? stub : Optional.empty(), biome);
    }

    /** Whether the cell's density roll lets this ruin stand there. Needs only the seed, so RuinLocator asks it first. */
    boolean passesDensity(long seed, ChunkPos chunk) {
        return density >= 1f || cellRoll(seed, chunk) < density;
    }

    /**
     * One roll per grid cell, the same for every ruin of the cell, so a tier's density thins out whole cells instead of
     * just shifting the weighted pick to another kind.
     */
    private static float cellRoll(long seed, ChunkPos chunk) {
        long h = seed ^ 0x5DEECE66DL ^ chunk.toLong() * 0x9E3779B97F4A7C15L;
        h = (h ^ (h >>> 30)) * 0xBF58476D1CE4E5B9L;
        h = (h ^ (h >>> 27)) * 0x94D049BB133111EBL;
        h ^= h >>> 31;
        return (h >>> 40) / (float) (1L << 24);
    }

    /**
     * Whether a structure from the sets in the tag may stand within `room` chunks. A set has only one exclusion zone (the
     * living villages use it), so the others are asked here where they would build.
     */
    static boolean crowded(GenerationContext context, ChunkPos chunk, TagKey<StructureSet> tag, int room) {
        return near(context, chunk, tag, room, (set, other) -> true);
    }

    /**
     * Whether another mod builds in the box or right beside it. Its candidate spots are close together and few of them get
     * used, so its structures are asked themselves. That takes a while: check this last.
     */
    static boolean taken(GenerationContext context, BoundingBox box) {
        BoundingBox wide = box.inflatedBy(GAP);
        int room = SectionPos.blockToSectionCoord(Math.max(wide.getXSpan(), wide.getZSpan()) / 2 + OTHER_MODS_REACH) + 1;
        return near(context, new ChunkPos(box.getCenter()), OTHER_MODS, room, (set, other) -> builds(context, set, other, wide));
    }

    private static boolean near(GenerationContext context, ChunkPos chunk, TagKey<StructureSet> tag, int room,
                                BiPredicate<StructureSet, ChunkPos> stands) {
        for (Holder<StructureSet> set : context.registryAccess().registryOrThrow(Registries.STRUCTURE_SET).getTagOrEmpty(tag)) {
            if (!(set.value().placement() instanceof RandomSpreadStructurePlacement spread)) continue;
            int cell = spread.spacing();
            for (int x = Math.floorDiv(chunk.x - room, cell); x <= Math.floorDiv(chunk.x + room, cell); x++) {
                for (int z = Math.floorDiv(chunk.z - room, cell); z <= Math.floorDiv(chunk.z + room, cell); z++) {
                    ChunkPos other = spread.getPotentialStructureChunk(context.seed(), x * cell, z * cell);
                    if (other.getChessboardDistance(chunk) <= room
                            && spread.applyAdditionalChunkRestrictions(other.x, other.z, context.seed())
                            && stands.test(set.value(), other)) return true;
                }
            }
        }
        return false;
    }

    private static boolean builds(GenerationContext context, StructureSet set, ChunkPos chunk, BoundingBox box) {
        for (StructureSet.StructureSelectionEntry entry : set.structures()) {
            Structure structure = entry.structure().value();
            GenerationContext there = new GenerationContext(context.registryAccess(), context.chunkGenerator(), context.biomeSource(),
                    context.randomState(), context.structureTemplateManager(), context.seed(), chunk, context.heightAccessor(),
                    structure.biomes()::contains);
            if (structure.findValidGenerationPoint(there).map(GenerationStub::getPiecesBuilder)
                    .filter(pieces -> !pieces.isEmpty()).map(StructurePiecesBuilder::getBoundingBox)
                    .filter(b -> b.intersects(box.minX(), box.minZ(), box.maxX(), box.maxZ())).isPresent()) return true;
        }
        return false;
    }

    private Verdict site(GenerationContext context, BoundingBox box) {
        ChunkGenerator generator = context.chunkGenerator();
        LevelHeightAccessor height = context.heightAccessor();
        RandomState random = context.randomState();
        int[] xs = {box.minX(), (box.minX() + box.maxX()) / 2, box.maxX()};
        int[] zs = {box.minZ(), (box.minZ() + box.maxZ()) / 2, box.maxZ()};
        int low = Integer.MAX_VALUE;
        int high = Integer.MIN_VALUE;
        for (int i = 0; i < 3; i++) {
            for (int j = 0; j < 3; j++) {
                int top = generator.getFirstOccupiedHeight(xs[i], zs[j], Heightmap.Types.WORLD_SURFACE_WG, height, random);
                int floor = generator.getFirstOccupiedHeight(xs[i], zs[j], Heightmap.Types.OCEAN_FLOOR_WG, height, random);
                int water = top - floor;
                if (surface == Surface.LAND) {
                    if (water > 0) return Verdict.WATER;
                    low = Math.min(low, top);
                    high = Math.max(high, top);
                } else if (water < (i == 1 && j == 1 ? 6 : 3)) {
                    return Verdict.WATER;
                }
            }
        }
        if (surface == Surface.SEA) return Verdict.OK;
        if (high - low > maxSlope) return Verdict.SLOPE;
        int centre = generator.getFirstOccupiedHeight(xs[1], zs[1], Heightmap.Types.WORLD_SURFACE_WG, height, random);
        return centre >= minY && centre <= maxY ? Verdict.OK : Verdict.ALTITUDE;
    }

    public enum Surface implements StringRepresentable {
        LAND("land"),
        /** Open water deep enough for a ship's hull; frozen oceans turn it into sea ice afterwards. */
        SEA("sea");

        public static final Codec<Surface> CODEC = StringRepresentable.fromEnum(Surface::values);
        private final String name;

        Surface(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }
    }
}
