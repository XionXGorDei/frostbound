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
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.chunk.ChunkGeneratorStructureState;
import net.minecraft.world.level.levelgen.LegacyRandomSource;
import net.minecraft.world.level.levelgen.WorldgenRandom;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureSet;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.minecraft.world.level.levelgen.structure.placement.StructurePlacement;

/**
 * What the ruin searches share, and the survey. The searches themselves (locate, tp, old maps) are in RuinSearch: the
 * vanilla one reads every grid cell of the search area from disk and runs site checks on the server thread, which
 * stalled it for seconds on a rare ruin far away.
 */
public final class RuinLocator {
    private RuinLocator() {}

    public record Hit(StructureStart start, Holder<Structure> structure) {
        public BlockPos centre() {
            return Ruins.footprint(start).getCenter();
        }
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
