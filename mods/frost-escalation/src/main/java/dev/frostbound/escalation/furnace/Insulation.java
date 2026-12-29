package dev.frostbound.escalation.furnace;

import java.util.IdentityHashMap;
import java.util.Map;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * How well a block keeps heat in, and whether air goes through it. Classes come from block tags
 * (data/frostescalation/tags/block/insulation/*.json), the numbers from FurnaceConfig.
 */
public final class Insulation {
    public static final TagKey<Block> EXCELLENT = tag("excellent");
    public static final TagKey<Block> GOOD = tag("good");
    public static final TagKey<Block> WOOD = tag("wood");
    public static final TagKey<Block> POOR = tag("poor");
    public static final TagKey<Block> THIN = tag("thin");
    public static final TagKey<Block> LEAKY = tag("leaky");

    /** What a face on the edge of the room is, for the leak list of the window. */
    public enum Kind { WALL, POOR, THIN, LEAKY, OPEN }

    /** Per state: bit 0/1/2 = the collision shape covers a whole face across the x/y/z axis; bit 7 = known. */
    private static final Map<BlockState, Byte> COVER = new IdentityHashMap<>();

    private Insulation() {}

    private static TagKey<Block> tag(String name) {
        return TagKey.create(Registries.BLOCK, FrostEscalation.id("insulation/" + name));
    }

    /** Heat lost through one face of this block per degree of difference. */
    public static double u(BlockState state) {
        if (state.is(EXCELLENT)) return FurnaceConfig.U_EXCELLENT.get();
        if (state.is(GOOD)) return FurnaceConfig.U_GOOD.get();
        if (state.is(WOOD)) return FurnaceConfig.U_WOOD.get();
        if (state.is(THIN)) return FurnaceConfig.U_THIN.get();
        if (state.is(POOR)) return FurnaceConfig.U_POOR.get();
        return FurnaceConfig.U_STONE.get();
    }

    public static Kind kind(BlockState state) {
        if (state.is(LEAKY)) return Kind.LEAKY;
        if (state.is(THIN)) return Kind.THIN;
        if (state.is(POOR)) return Kind.POOR;
        return Kind.WALL;
    }

    /**
     * Does this block stop air going through it along the axis of {@code dir}? Air passes empty shapes and shapes
     * that leave part of the face open (a slab seen from the side, an open door seen edge on); leaky blocks count as
     * barriers of their own class, they lose heat like a gap but are not part of the room.
     */
    public static boolean blocks(BlockGetter level, BlockPos pos, BlockState state, Direction dir) {
        if (state.isAir()) return false;
        // a heat pipe through a wall is sealed in it: no hole around the pipe
        if (state.getBlock() instanceof dev.frostbound.escalation.heating.HeatPipeBlock) return true;
        // an open fence gate is a hole; a closed one, a fence or bars let air through like a gap
        if (state.is(LEAKY)) return !(state.hasProperty(BlockStateProperties.OPEN) && state.getValue(BlockStateProperties.OPEN));
        Byte known = COVER.get(state);
        if (known == null) {
            known = (byte) (0x80 | coverBits(state.getCollisionShape(level, pos)));
            COVER.put(state, known);
        }
        return (known & (1 << dir.getAxis().ordinal())) != 0;
    }

    private static int coverBits(VoxelShape shape) {
        if (shape.isEmpty()) return 0;
        int bits = 0;
        for (Direction.Axis axis : Direction.Axis.values()) {
            if (covers(shape, axis)) bits |= 1 << axis.ordinal();
        }
        return bits;
    }

    /** The shape seen along the axis covers the whole unit square (checked on a 16x16 grid). */
    private static boolean covers(VoxelShape shape, Direction.Axis axis) {
        boolean[] grid = new boolean[256];
        for (AABB box : shape.toAabbs()) {
            double u0, u1, v0, v1;
            switch (axis) {
                case X -> { u0 = box.minZ; u1 = box.maxZ; v0 = box.minY; v1 = box.maxY; }
                case Y -> { u0 = box.minX; u1 = box.maxX; v0 = box.minZ; v1 = box.maxZ; }
                default -> { u0 = box.minX; u1 = box.maxX; v0 = box.minY; v1 = box.maxY; }
            }
            int i0 = Math.max(0, (int) Math.floor(u0 * 16 + 0.01)), i1 = Math.min(16, (int) Math.ceil(u1 * 16 - 0.01));
            int j0 = Math.max(0, (int) Math.floor(v0 * 16 + 0.01)), j1 = Math.min(16, (int) Math.ceil(v1 * 16 - 0.01));
            for (int i = i0; i < i1; i++) {
                for (int j = j0; j < j1; j++) grid[i * 16 + j] = true;
            }
        }
        for (boolean b : grid) {
            if (!b) return false;
        }
        return true;
    }
}
