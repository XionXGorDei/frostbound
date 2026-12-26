package dev.frostbound.escalation.ruin;

import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.HolderSet;
import net.minecraft.core.SectionPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.LevelHeightAccessor;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.chunk.ChunkGeneratorStructureState;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.LegacyRandomSource;
import net.minecraft.world.level.levelgen.WorldgenRandom;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureCheckResult;
import net.minecraft.world.level.levelgen.structure.StructureSet;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.minecraft.world.level.levelgen.structure.placement.StructurePlacement;

/**
 * Finding ruins without stalling the server. The vanilla search reads every grid cell of the search area from disk;
 * a ruin kind that only exists in one distance band would make it read thousands of cells for nothing (and trip the
 * watchdog). Here a cell is dropped before any disk or generator work when the grid does not build in it or the
 * distance band and density roll of every wanted ruin rule it out.
 */
public final class RuinLocator {
    private RuinLocator() {}

    public record Hit(StructureStart start, Holder<Structure> structure) {
        public BlockPos centre() {
            return Ruins.footprint(start).getCenter();
        }
    }

    /**
     * Nearest ruin among the targets, ring by ring of grid cells around the position (the nearest hit of the first ring
     * that has one). With skipFound, ruins a player has already found or a map already points to are passed over, and
     * the hit gets reserved for this map. Runs on the calling thread (old maps, from loot); the commands use
     * {@link RuinSearch}, which finds the same ruins without holding the server thread.
     */
    public static Hit find(ServerLevel level, HolderSet<Structure> targets, BlockPos from, int maxRings, boolean skipFound) {
        ChunkGeneratorStructureState state = level.getChunkSource().getGeneratorState();
        RandomSpreadStructurePlacement placement = placement(state, targets);
        if (placement == null) return null;
        StructureManager manager = level.structureManager();
        RuinData data = RuinData.get(level);
        int spacing = placement.spacing();
        int cx = SectionPos.blockToSectionCoord(from.getX());
        int cz = SectionPos.blockToSectionCoord(from.getZ());
        for (int ring = 0; ring <= maxRings; ring++) {
            Hit best = null;
            double bestDist = Double.MAX_VALUE;
            for (int dx = -ring; dx <= ring; dx++) {
                for (int dz = -ring; dz <= ring; dz++) {
                    if (Math.max(Math.abs(dx), Math.abs(dz)) != ring) continue;
                    ChunkPos chunk = placement.getPotentialStructureChunk(state.getLevelSeed(), cx + spacing * dx, cz + spacing * dz);
                    Hit hit = check(level, state, manager, data, placement, targets, chunk, skipFound);
                    if (hit == null) continue;
                    double d = hit.centre().distSqr(from);
                    if (d < bestDist) {
                        bestDist = d;
                        best = hit;
                    }
                }
            }
            if (best != null) {
                if (skipFound) manager.addReference(best.start());
                return best;
            }
        }
        return null;
    }

    /**
     * A wanted ruin that started in this cell's chunk. The cheap checks come first; the vanilla structure check after
     * them reads the chunk's starts from disk, or runs the ruin's site check if the chunk was never generated, and
     * remembers either answer.
     */
    private static Hit check(ServerLevel level, ChunkGeneratorStructureState state, StructureManager manager, RuinData data,
                             StructurePlacement placement, HolderSet<Structure> targets, ChunkPos chunk, boolean skipFound) {
        if (!placement.isStructureChunk(state, chunk.x, chunk.z)) return null;
        for (Holder<Structure> holder : targets) {
            if (!(holder.value() instanceof RuinStructure ruin)) continue;
            if (!RuinTiers.inBand(ruin.tier(), chunk.getMiddleBlockX(), chunk.getMiddleBlockZ())) continue;
            if (!ruin.passesDensity(state.getLevelSeed(), chunk)) continue;
            StructureCheckResult result = manager.checkStructurePresence(chunk, ruin, placement, skipFound);
            if (result == StructureCheckResult.START_NOT_PRESENT) continue;
            ChunkAccess access = level.getChunk(chunk.x, chunk.z, ChunkStatus.STRUCTURE_STARTS);
            StructureStart start = manager.getStartForStructure(SectionPos.bottomOf(access), ruin, access);
            if (start == null || !start.isValid()) continue;
            if (skipFound) {
                if (!start.canBeReferenced()) continue;
                RuinData.Entry entry = data.peek(start.getChunkPos().toLong());
                if (entry != null && !entry.found.isEmpty()) continue;
            }
            return new Hit(start, holder);
        }
        return null;
    }

    static RandomSpreadStructurePlacement placement(ChunkGeneratorStructureState state, HolderSet<Structure> targets) {
        for (Holder<Structure> holder : targets) {
            for (StructurePlacement p : state.getPlacementsForStructure(holder)) {
                if (p instanceof RandomSpreadStructurePlacement spread) return spread;
            }
        }
        return null;
    }

    /** What the grid would put down around a position, computed from the generator alone (no chunks are loaded). */
    public record Survey(int cells, int gridSkipped, int empty, Map<String, Integer> placed, Map<RuinStructure.Verdict, Integer> rejected,
                         List<String> nearestByKind, Map<String, Map<RuinStructure.Verdict, Integer>> byStructure,
                         Map<String, Integer> biomes, List<String> sites) {}

    /**
     * Touches only the generator, never chunks, entities or the level itself, so it may run on a worker thread like
     * world generation does. The ruins get a bare height range instead of the level, as they do from a chunk there.
     */
    public static Survey survey(ServerLevel level, BlockPos from, int radius) {
        ChunkGeneratorStructureState state = level.getChunkSource().getGeneratorState();
        StructureSet set = null;
        for (Holder<StructureSet> holder : state.possibleStructureSets()) {
            if (holder.value().structures().stream().anyMatch(e -> e.structure().value() instanceof RuinStructure)) set = holder.value();
        }
        Map<String, Integer> placed = new TreeMap<>();
        Map<RuinStructure.Verdict, Integer> rejected = new EnumMap<>(RuinStructure.Verdict.class);
        Map<String, Double> nearest = new TreeMap<>();
        Map<String, Map<RuinStructure.Verdict, Integer>> byStructure = new TreeMap<>();
        Map<String, Integer> biomes = new TreeMap<>();
        List<String> sites = new ArrayList<>();
        if (set == null || !(set.placement() instanceof RandomSpreadStructurePlacement placement)) {
            return new Survey(0, 0, 0, placed, rejected, List.of(), byStructure, Map.of(), List.of());
        }
        ChunkGenerator generator = level.getChunkSource().getGenerator();
        LevelHeightAccessor height = LevelHeightAccessor.create(level.getMinBuildHeight(), level.getHeight());
        int spacing = placement.spacing();
        int rings = radius / (spacing * 16) + 1;
        int cx = SectionPos.blockToSectionCoord(from.getX());
        int cz = SectionPos.blockToSectionCoord(from.getZ());
        int cells = 0, gridSkipped = 0, empty = 0;
        for (int dx = -rings; dx <= rings; dx++) {
            for (int dz = -rings; dz <= rings; dz++) {
                ChunkPos chunk = placement.getPotentialStructureChunk(state.getLevelSeed(), cx + spacing * dx, cz + spacing * dz);
                double dist = Math.hypot(chunk.getMiddleBlockX() - from.getX(), chunk.getMiddleBlockZ() - from.getZ());
                if (dist > radius) continue;
                cells++;
                if (!placement.isStructureChunk(state, chunk.x, chunk.z)) {
                    gridSkipped++;
                    continue;
                }
                // The same weighted pick with retries that ChunkGenerator does when it generates the chunk.
                List<StructureSet.StructureSelectionEntry> entries = new ArrayList<>(set.structures());
                WorldgenRandom random = new WorldgenRandom(new LegacyRandomSource(0L));
                random.setLargeFeatureSeed(state.getLevelSeed(), chunk.x, chunk.z);
                int total = entries.stream().mapToInt(StructureSet.StructureSelectionEntry::weight).sum();
                String winner = null;
                while (!entries.isEmpty() && winner == null) {
                    int roll = random.nextInt(total);
                    int k = 0;
                    for (StructureSet.StructureSelectionEntry e : entries) {
                        roll -= e.weight();
                        if (roll < 0) break;
                        k++;
                    }
                    StructureSet.StructureSelectionEntry entry = entries.get(k);
                    if (entry.structure().value() instanceof RuinStructure ruin) {
                        Structure.GenerationContext context = new Structure.GenerationContext(level.registryAccess(), generator,
                                generator.getBiomeSource(), level.getChunkSource().randomState(), level.getStructureManager(),
                                state.getLevelSeed(), chunk, height, ruin.biomes()::contains);
                        RuinStructure.Result result = ruin.evaluate(context);
                        RuinStructure.Verdict verdict = result.verdict();
                        if (result.biome() != null && winner == null) {
                            biomes.merge(result.biome().unwrapKey().map(key -> key.location().getPath()).orElse("?") + (verdict == RuinStructure.Verdict.OK ? "+" : ""), 1, Integer::sum);
                        }
                        if (verdict != RuinStructure.Verdict.BAND) {
                            byStructure.computeIfAbsent(ruin.kind() + "_t" + ruin.tier(), key -> new EnumMap<>(RuinStructure.Verdict.class))
                                    .merge(verdict, 1, Integer::sum);
                        }
                        if (verdict == RuinStructure.Verdict.OK) {
                            winner = ruin.kind() + " T" + ruin.tier();
                            BlockPos at = result.stub().map(Structure.GenerationStub::position).orElse(chunk.getMiddleBlockPosition(0));
                            sites.add(ruin.kind() + " " + ruin.tier() + " " + at.getX() + " " + at.getY() + " " + at.getZ() + " "
                                    + result.biome().unwrapKey().map(key -> key.location().getPath()).orElse("?"));
                            nearest.merge(ruin.kind(), dist, Math::min);
                        } else {
                            rejected.merge(verdict, 1, Integer::sum);
                        }
                    }
                    entries.remove(k);
                    total -= entry.weight();
                }
                if (winner == null) empty++;
                else placed.merge(winner, 1, Integer::sum);
            }
        }
        List<String> near = new ArrayList<>();
        nearest.forEach((kind, d) -> near.add(kind + " " + Math.round(d)));
        return new Survey(cells, gridSkipped, empty, placed, rejected, near, byStructure, biomes, sites);
    }
}
