package dev.frostbound.escalation.ruin;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.SectionPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.Mth;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureStart;

/**
 * Builds a ruin into terrain that already exists (/frost ruins place), e.g. near spawn on a world explored before
 * ruins existed. Natural generation shapes the ground with terrain adaptation while the chunk is still noise; here the
 * chunks are finished, so the ground is fitted by hand first: filled up to the floor under the ruin, cut down to it
 * inside, and eased back to the natural height over a few blocks around. Then the ruin is placed and registered like a
 * generated one, so guards, discovery and the eye of the storm work.
 */
public final class RuinPlacer {
    private static final int MARGIN = 3;

    private RuinPlacer() {}

    public static StructureStart place(ServerLevel level, Holder<Structure> holder, BlockPos pos) {
        Structure structure = holder.value();
        ChunkGenerator generator = level.getChunkSource().getGenerator();
        StructureStart start;
        RuinStructure.FORCE.set(true);
        try {
            start = structure.generate(level.registryAccess(), generator, generator.getBiomeSource(), level.getChunkSource().randomState(),
                    level.getStructureManager(), level.getSeed(), new ChunkPos(pos), 0, level, b -> true);
        } finally {
            RuinStructure.FORCE.set(false);
        }
        if (!start.isValid()) return start;
        BoundingBox box = Ruins.footprint(start);
        boolean sea = structure instanceof RuinStructure ruin && ruin.isAtSea();
        BlockState dominant = Blocks.GRASS_BLOCK.defaultBlockState();
        if (!sea) {
            // The generator's height at the centre knows nothing of rivers, builds or edits: sit on the real ground.
            List<Integer> heights = new ArrayList<>();
            Map<BlockState, Integer> surfaces = new HashMap<>();
            for (int x = box.minX(); x <= box.maxX(); x += 2) {
                for (int z = box.minZ(); z <= box.maxZ(); z += 2) {
                    int top = groundTop(level, x, z);
                    BlockState above = level.getBlockState(new BlockPos(x, top + 1, z));
                    if (!above.getFluidState().isEmpty()) continue;
                    heights.add(top);
                    surfaces.merge(level.getBlockState(new BlockPos(x, top, z)), 1, Integer::sum);
                }
            }
            if (!heights.isEmpty()) {
                heights.sort(null);
                int dy = heights.get(heights.size() / 2) - box.minY();
                if (dy != 0) start.getPieces().forEach(piece -> piece.move(0, dy, 0));
                box = Ruins.footprint(start);
                dominant = surfaceOf(surfaces.entrySet().stream().max(Map.Entry.comparingByValue()).get().getKey(), dominant);
            }
        }
        BoundingBox area = box.inflatedBy(MARGIN + 1);
        ChunkPos from = new ChunkPos(SectionPos.blockToSectionCoord(area.minX()), SectionPos.blockToSectionCoord(area.minZ()));
        ChunkPos to = new ChunkPos(SectionPos.blockToSectionCoord(area.maxX()), SectionPos.blockToSectionCoord(area.maxZ()));
        ChunkPos.rangeClosed(from, to).forEach(cp -> level.getChunk(cp.x, cp.z));
        if (!sea) fitGround(level, box, dominant);

        long startKey = start.getChunkPos().toLong();
        ChunkPos.rangeClosed(from, to).forEach(cp -> {
            ChunkAccess chunk = level.getChunk(cp.x, cp.z);
            start.placeInChunk(level, level.structureManager(), generator, level.getRandom(),
                    new BoundingBox(cp.getMinBlockX(), level.getMinBuildHeight(), cp.getMinBlockZ(),
                            cp.getMaxBlockX(), level.getMaxBuildHeight() - 1, cp.getMaxBlockZ()), cp);
            chunk.addReferenceForStructure(structure, startKey);
            chunk.setUnsaved(true);
        });
        ChunkAccess home = level.getChunk(start.getChunkPos().x, start.getChunkPos().z);
        home.setStartForStructure(structure, start);
        home.setUnsaved(true);
        return start;
    }

    /** Layer 0 of the template sits at box.minY: that is where the ground surface has to be. */
    private static void fitGround(ServerLevel level, BoundingBox box, BlockState dominant) {
        int floor = box.minY();
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int x = box.minX() - MARGIN; x <= box.maxX() + MARGIN; x++) {
            for (int z = box.minZ() - MARGIN; z <= box.maxZ() + MARGIN; z++) {
                int dx = Math.max(0, Math.max(box.minX() - x, x - box.maxX()));
                int dz = Math.max(0, Math.max(box.minZ() - z, z - box.maxZ()));
                double out = Math.sqrt(dx * dx + dz * dz);
                if (out > MARGIN) continue;
                int top = groundTop(level, x, z);
                BlockState above = level.getBlockState(p.set(x, top + 1, z));
                boolean wet = !above.getFluidState().isEmpty();
                boolean snowy = above.is(Blocks.SNOW);
                int target = out == 0 ? floor : Mth.floor(Mth.lerp(out / (MARGIN + 1), floor, top) + 0.5);
                BlockState surface = wet ? dominant : surfaceOf(level.getBlockState(p.set(x, top, z)), dominant);
                if (top < target) {
                    for (int y = top; y < target; y++) level.setBlock(p.set(x, y, z), fillFor(surface), Block.UPDATE_CLIENTS);
                    level.setBlock(p.set(x, target, z), surface, Block.UPDATE_CLIENTS);
                } else if (top > target) {
                    for (int y = target + 1; y <= top + 1; y++) level.setBlock(p.set(x, y, z), Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS);
                    level.setBlock(p.set(x, target, z), surface, Block.UPDATE_CLIENTS);
                }
                // Keep the snow cover the ground had; the ruin's own blocks overwrite it where they stand.
                if (snowy && top != target && level.getBlockState(p.set(x, target + 1, z)).isAir()) {
                    level.setBlock(p, Blocks.SNOW.defaultBlockState(), Block.UPDATE_CLIENTS);
                }
                // Trees whose trunk stood in the footprint would leave their crowns floating: clear the column above.
                if (out == 0) {
                    for (int y = target + 1; y <= target + 24; y++) {
                        BlockState s = level.getBlockState(p.set(x, y, z));
                        if (s.is(BlockTags.LOGS) || s.is(BlockTags.LEAVES) || (s.canBeReplaced() && !s.is(Blocks.SNOW))) {
                            if (!s.isAir()) level.setBlock(p, Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS);
                        }
                    }
                }
            }
        }
    }

    /** Highest real ground block: below snow layers, plants, trunks, leaves and water. */
    private static int groundTop(ServerLevel level, int x, int z) {
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        int top = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z) - 1;
        while (top > level.getMinBuildHeight() && !isGround(level.getBlockState(p.set(x, top, z)))) top--;
        return top;
    }

    private static boolean isGround(BlockState state) {
        return !state.isAir() && !state.canBeReplaced() && state.getFluidState().isEmpty()
                && !state.is(BlockTags.LOGS) && !state.is(BlockTags.LEAVES);
    }

    private static BlockState surfaceOf(BlockState top, BlockState fallback) {
        if (top.is(Blocks.GRASS_BLOCK) || top.is(Blocks.SNOW_BLOCK) || top.is(Blocks.SAND) || top.is(Blocks.PODZOL)
                || top.is(Blocks.COARSE_DIRT) || top.is(Blocks.MYCELIUM) || top.is(Blocks.RED_SAND)) return top;
        if (top.is(BlockTags.BASE_STONE_OVERWORLD)) return top;
        return fallback;
    }

    private static BlockState fillFor(BlockState surface) {
        if (surface.is(Blocks.SAND)) return Blocks.SANDSTONE.defaultBlockState();
        if (surface.is(Blocks.RED_SAND)) return Blocks.RED_SANDSTONE.defaultBlockState();
        return Blocks.DIRT.defaultBlockState();
    }
}
