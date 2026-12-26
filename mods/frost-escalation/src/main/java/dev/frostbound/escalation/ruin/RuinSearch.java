package dev.frostbound.escalation.ruin;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;

import dev.frostbound.escalation.mixin.StructureCheckAccessor;
import dev.frostbound.escalation.mixin.StructureManagerAccessor;
import it.unimi.dsi.fastutil.longs.Long2BooleanMap;
import it.unimi.dsi.fastutil.longs.Long2BooleanOpenHashMap;
import net.minecraft.Util;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.HolderSet;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.SectionPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.TickTask;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.LevelHeightAccessor;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.chunk.ChunkGeneratorStructureState;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.LegacyRandomSource;
import net.minecraft.world.level.levelgen.RandomState;
import net.minecraft.world.level.levelgen.WorldgenRandom;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureCheckResult;
import net.minecraft.world.level.levelgen.structure.StructureSet;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplateManager;

/**
 * The ruin search of /frost ruins locate and tp, split so the server thread is never held for long. Ring by ring, a
 * worker thread works out from the generator alone which wanted ruins could start in each grid cell, and for a cell where
 * one could, which ruin the generator's own weighted pick puts there. The server thread then puts each cell to the
 * vanilla structure check, a few milliseconds per turn: a chunk that was generated answers from memory or from disk, the
 * others take the worker's answer. Same hits as {@link RuinLocator#find} (the nearest of the first ring that has one),
 * and no chunk gets generated for it.
 */
public final class RuinSearch {
    /** How long the server thread may spend on the search before it lets the tick go on. */
    private static final long TURN_NANOS = 5_000_000L;
    /** Per target in a cell: its distance band or density roll rules it out, its site check fails, or it fits. */
    private static final byte RULED_OUT = 0, NO = 1, FITS = 2;

    private final ServerLevel level;
    private final MinecraftServer server;
    private final List<Holder<Structure>> targets;
    private final BlockPos from;
    private final int maxRings;
    private final ChunkGeneratorStructureState state;
    private final RandomSpreadStructurePlacement placement;
    private final StructureSet set;
    private final long seed;
    private final RegistryAccess registries;
    private final ChunkGenerator generator;
    private final RandomState randomState;
    private final StructureTemplateManager templates;
    private final LevelHeightAccessor height;
    private final CompletableFuture<RuinLocator.Hit> result = new CompletableFuture<>();
    private volatile boolean finished;
    // The server thread's side.
    private final ArrayDeque<Ring> planned = new ArrayDeque<>();
    private int nextCell;
    private RuinLocator.Hit best;
    private double bestDist = Double.MAX_VALUE;

    /** start: what the generator puts in the cell's chunk, worked out only when one of the targets fits there. */
    private record Cell(ChunkPos chunk, byte[] fits, StructureStart start) {}

    private record Ring(int index, List<Cell> cells) {}

    private RuinSearch(ServerLevel level, HolderSet<Structure> targets, BlockPos from, int maxRings,
                       RandomSpreadStructurePlacement placement, StructureSet set) {
        this.level = level;
        this.server = level.getServer();
        this.targets = targets.stream().toList();
        this.from = from;
        this.maxRings = maxRings;
        this.state = level.getChunkSource().getGeneratorState();
        this.placement = placement;
        this.set = set;
        this.seed = state.getLevelSeed();
        this.registries = level.registryAccess();
        this.generator = level.getChunkSource().getGenerator();
        this.randomState = level.getChunkSource().randomState();
        this.templates = level.getStructureManager();
        // The ruins get a bare height range instead of the level, as they do from a chunk during world generation.
        this.height = LevelHeightAccessor.create(level.getMinBuildHeight(), level.getHeight());
    }

    /**
     * Starts the search and returns at once. The future completes on the server thread, with null when no target stands
     * within maxRings rings of grid cells. It is cancelled (on any thread) when the server stops first.
     */
    public static CompletableFuture<RuinLocator.Hit> find(ServerLevel level, HolderSet<Structure> targets, BlockPos from, int maxRings) {
        ChunkGeneratorStructureState state = level.getChunkSource().getGeneratorState();
        RandomSpreadStructurePlacement placement = RuinLocator.placement(state, targets);
        StructureSet set = placement == null ? null : setOf(state, placement, targets);
        if (set == null) return CompletableFuture.completedFuture(null);
        RuinSearch search = new RuinSearch(level, targets, from, maxRings, placement, set);
        CompletableFuture.runAsync(search::plan, Util.backgroundExecutor());
        return search.result;
    }

    private static StructureSet setOf(ChunkGeneratorStructureState state, RandomSpreadStructurePlacement placement, HolderSet<Structure> targets) {
        for (Holder<StructureSet> holder : state.possibleStructureSets()) {
            StructureSet set = holder.value();
            if (set.placement() == placement && set.structures().stream().anyMatch(e -> targets.contains(e.structure()))) return set;
        }
        return null;
    }

    /** Worker thread: one ring after the other, handed to the server thread, until it finds a hit or the rings run out. */
    private void plan() {
        try {
            for (int ring = 0; ring <= maxRings; ring++) {
                Ring next = planRing(ring);
                if (next == null) {
                    if (!server.isRunning()) stop();
                    return;
                }
                server.execute(() -> accept(next));
            }
        } catch (Throwable error) {
            finished = true;
            server.execute(() -> {
                if (server.isSameThread()) result.completeExceptionally(error);
            });
        }
    }

    /** Worker thread. Null once the search is over. */
    private Ring planRing(int ring) {
        int cx = SectionPos.blockToSectionCoord(from.getX());
        int cz = SectionPos.blockToSectionCoord(from.getZ());
        int spacing = placement.spacing();
        List<Cell> cells = new ArrayList<>();
        for (int dx = -ring; dx <= ring; dx++) {
            for (int dz = -ring; dz <= ring; dz++) {
                if (Math.max(Math.abs(dx), Math.abs(dz)) != ring) continue;
                if (finished || !server.isRunning()) return null;
                ChunkPos chunk = placement.getPotentialStructureChunk(seed, cx + spacing * dx, cz + spacing * dz);
                if (!placement.isStructureChunk(state, chunk.x, chunk.z)) continue;
                byte[] fits = null;
                boolean any = false;
                for (int i = 0; i < targets.size(); i++) {
                    if (!(targets.get(i).value() instanceof RuinStructure ruin)) continue;
                    if (!RuinTiers.inBand(ruin.tier(), chunk.getMiddleBlockX(), chunk.getMiddleBlockZ()) || !ruin.passesDensity(seed, chunk)) continue;
                    if (fits == null) fits = new byte[targets.size()];
                    // What StructureCheck would work out on the server thread for a chunk that was never generated.
                    boolean fit = ruin.findValidGenerationPoint(context(ruin, chunk)).isPresent();
                    fits[i] = fit ? FITS : NO;
                    any |= fit;
                }
                if (fits != null) cells.add(new Cell(chunk, fits, any ? pick(chunk) : null));
            }
        }
        return new Ring(ring, cells);
    }

    private Structure.GenerationContext context(Structure structure, ChunkPos chunk) {
        return new Structure.GenerationContext(registries, generator, generator.getBiomeSource(), randomState, templates, seed, chunk,
                height, structure.biomes()::contains);
    }

    /**
     * What ChunkGenerator.createStructures puts in this chunk from the ruins set: the same weighted pick with retries and the
     * same Structure.generate, so the start is the one the chunk gets when it is generated.
     */
    private StructureStart pick(ChunkPos chunk) {
        List<StructureSet.StructureSelectionEntry> entries = new ArrayList<>(set.structures());
        WorldgenRandom random = new WorldgenRandom(new LegacyRandomSource(0L));
        random.setLargeFeatureSeed(seed, chunk.x, chunk.z);
        int total = entries.stream().mapToInt(StructureSet.StructureSelectionEntry::weight).sum();
        while (!entries.isEmpty()) {
            int roll = random.nextInt(total);
            int k = 0;
            for (StructureSet.StructureSelectionEntry e : entries) {
                roll -= e.weight();
                if (roll < 0) break;
                k++;
            }
            StructureSet.StructureSelectionEntry entry = entries.get(k);
            Structure structure = entry.structure().value();
            StructureStart start = structure.generate(registries, generator, generator.getBiomeSource(), randomState, templates, seed,
                    chunk, 0, height, structure.biomes()::contains);
            if (start.isValid()) return start;
            entries.remove(k);
            total -= entry.weight();
        }
        return null;
    }

    /** Server thread (from the worker's execute; after a stop that runs on the worker, so it bails out). */
    private void accept(Ring ring) {
        if (finished) return;
        if (!server.isSameThread() || !server.isRunning()) {
            stop();
            return;
        }
        planned.add(ring);
        if (planned.size() == 1) work();
    }

    /** The server is going down: give up, and let whoever waits know (a lock must not stay taken in singleplayer). */
    private void stop() {
        finished = true;
        result.cancel(false);
    }

    /** Server thread: checks the planned cells in order until the turn is used up, then queues the rest for a later task. */
    private void work() {
        if (finished) return;
        try {
            long end = Util.getNanos() + TURN_NANOS;
            while (!planned.isEmpty()) {
                Ring ring = planned.peek();
                while (nextCell < ring.cells().size()) {
                    if (!server.isRunning()) {
                        stop();
                        return;
                    }
                    if (Util.getNanos() > end) {
                        // execute() could run it right here: queue it behind whatever else waits for the server thread.
                        server.tell(new TickTask(server.getTickCount(), this::work));
                        return;
                    }
                    RuinLocator.Hit hit = resolve(ring.cells().get(nextCell++));
                    if (hit == null) continue;
                    double d = hit.centre().distSqr(from);
                    if (d < bestDist) {
                        bestDist = d;
                        best = hit;
                    }
                }
                planned.poll();
                nextCell = 0;
                if (best != null || ring.index() == maxRings) {
                    finished = true;
                    result.complete(best);
                    return;
                }
            }
        } catch (Throwable error) {
            finished = true;
            result.completeExceptionally(error);
        }
    }

    /**
     * A wanted ruin that starts in this cell's chunk, as RuinLocator.check finds it, except that a chunk which was never
     * generated is not generated now: the vanilla check gets the worker's site check instead of running its own, and the
     * start is the one the generator's pick will put there.
     */
    private RuinLocator.Hit resolve(Cell cell) {
        StructureManager manager = level.structureManager();
        Map<Structure, Long2BooleanMap> siteChecks = ((StructureCheckAccessor) ((StructureManagerAccessor) manager)
                .frostescalation$structureCheck()).frostescalation$featureChecks();
        for (int i = 0; i < targets.size(); i++) {
            byte fit = cell.fits()[i];
            if (fit == RULED_OUT) continue;
            Holder<Structure> holder = targets.get(i);
            Structure ruin = holder.value();
            // Only read when the chunk is neither in memory nor on disk, and the same answer the check would compute.
            siteChecks.computeIfAbsent(ruin, s -> new Long2BooleanOpenHashMap()).put(cell.chunk().toLong(), fit == FITS);
            StructureCheckResult result = manager.checkStructurePresence(cell.chunk(), ruin, placement, false);
            if (result == StructureCheckResult.START_NOT_PRESENT) continue;
            StructureStart start;
            if (result == StructureCheckResult.CHUNK_LOAD_NEEDED && fit == FITS) {
                start = cell.start() != null && cell.start().getStructure() == ruin ? cell.start() : null;
            } else {
                // The chunk exists: read its start like the synchronous search does.
                ChunkAccess access = level.getChunk(cell.chunk().x, cell.chunk().z, ChunkStatus.STRUCTURE_STARTS);
                start = manager.getStartForStructure(SectionPos.bottomOf(access), ruin, access);
            }
            if (start != null && start.isValid()) return new RuinLocator.Hit(start, holder);
        }
        return null;
    }
}
