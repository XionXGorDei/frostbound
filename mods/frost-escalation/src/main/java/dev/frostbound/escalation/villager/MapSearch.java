package dev.frostbound.escalation.villager;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.function.BooleanSupplier;

import org.jetbrains.annotations.Nullable;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.HolderSet;
import net.minecraft.core.SectionPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.chunk.ChunkGeneratorStructureState;
import net.minecraft.world.level.levelgen.LegacyRandomSource;
import net.minecraft.world.level.levelgen.WorldgenRandom;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureSet;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;

/**
 * Predicts where the targets of a map stand without loading or generating a single chunk: ring by ring over the grid of
 * their structure set, the same weighted pick with retries that ChunkGenerator.createStructures makes, each pick checked
 * with Structure.findValidGenerationPoint. That is pure worldgen code (the generator runs it on its worker threads), so
 * this runs on the map search thread and no chunk is ever generated for a map.
 */
final class MapSearch {
    /** A predicted target: the start chunk, the structure built there and where its start stands. */
    record Candidate(ChunkPos chunk, Holder<Structure> structure, BlockPos pos, double dist) {}

    private record Built(Holder<Structure> structure, BlockPos pos) {}

    private MapSearch() {}

    /** Up to max candidates, nearest ring first, nearest first inside a ring; stops early when cancelled. */
    static List<Candidate> candidates(ServerLevel level, StructureMaps.Kind kind, BlockPos from, int rings, int max, BooleanSupplier cancelled) {
        List<Candidate> out = new ArrayList<>();
        HolderSet<Structure> targets = StructureMaps.targets(level, kind);
        if (targets == null || targets.size() == 0) return out;
        ChunkGeneratorStructureState state = level.getChunkSource().getGeneratorState();
        StructureSet set = null;
        for (Holder<StructureSet> holder : state.possibleStructureSets()) {
            if (holder.value().structures().stream().anyMatch(e -> targets.contains(e.structure()))) {
                set = holder.value();
                break;
            }
        }
        if (set == null || !(set.placement() instanceof RandomSpreadStructurePlacement placement)) return out;
        ChunkGenerator generator = level.getChunkSource().getGenerator();
        long seed = state.getLevelSeed();
        int spacing = placement.spacing();
        int cx = SectionPos.blockToSectionCoord(from.getX());
        int cz = SectionPos.blockToSectionCoord(from.getZ());
        for (int ring = 0; ring <= rings && out.size() < max; ring++) {
            List<Candidate> found = new ArrayList<>();
            for (int dx = -ring; dx <= ring; dx++) {
                for (int dz = -ring; dz <= ring; dz++) {
                    if (Math.max(Math.abs(dx), Math.abs(dz)) != ring) continue;
                    if (cancelled.getAsBoolean()) return out;
                    ChunkPos chunk = placement.getPotentialStructureChunk(seed, cx + spacing * dx, cz + spacing * dz);
                    if (!placement.isStructureChunk(state, chunk.x, chunk.z)) continue;
                    Built built = generated(level, generator, seed, set, chunk);
                    if (built != null && targets.contains(built.structure())) {
                        found.add(new Candidate(chunk, built.structure(), built.pos(), built.pos().distSqr(from)));
                    }
                }
            }
            found.sort(Comparator.comparingDouble(Candidate::dist));
            out.addAll(found);
        }
        return out.size() > max ? out.subList(0, max) : out;
    }

    /** The structure of the set the generator builds in this chunk and its start, or null: its weighted pick with retries. */
    @Nullable
    private static Built generated(ServerLevel level, ChunkGenerator generator, long seed, StructureSet set, ChunkPos chunk) {
        List<StructureSet.StructureSelectionEntry> entries = new ArrayList<>(set.structures());
        if (entries.size() == 1) return valid(level, generator, seed, entries.get(0).structure(), chunk);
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
            Built built = valid(level, generator, seed, entry.structure(), chunk);
            if (built != null) return built;
            entries.remove(k);
            total -= entry.weight();
        }
        return null;
    }

    @Nullable
    private static Built valid(ServerLevel level, ChunkGenerator generator, long seed, Holder<Structure> structure, ChunkPos chunk) {
        Structure.GenerationContext context = new Structure.GenerationContext(level.registryAccess(), generator, generator.getBiomeSource(),
                level.getChunkSource().randomState(), level.getStructureManager(), seed, chunk, level, structure.value().biomes()::contains);
        return structure.value().findValidGenerationPoint(context).map(stub -> new Built(structure, stub.position())).orElse(null);
    }
}
