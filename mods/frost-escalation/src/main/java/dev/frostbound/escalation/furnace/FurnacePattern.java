package dev.frostbound.escalation.furnace;

import java.util.ArrayList;
import java.util.List;

import javax.annotation.Nullable;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * The shape of the furnace: 3x3, five high, the heart in the middle of the front of the second layer.
 * Local coordinates face north: x -1..1 (east is +x), y -1..3 (the heart is y 0), z 0..2 (0 = the front row).
 * <pre>
 *   y -1  casing firebrick casing | firebrick firebrick firebrick | casing firebrick casing
 *   y  0  casing HEART casing     | grate firebrick grate         | casing grate casing
 *   y  1  casing casing casing    | casing firebrick casing       | casing casing casing
 *   y 2,3 the middle column only: flue
 * </pre>
 */
public final class FurnacePattern {
    public record Entry(BlockPos local, PartKind kind) {}

    public record Problem(BlockPos pos, PartKind wanted) {}

    /** Every block of the furnace except the heart. */
    public static final List<Entry> ENTRIES = build();
    /** Formed parts are being written or reverted: their onRemove must not start another disassembly. */
    private static boolean busy;

    private FurnacePattern() {}

    private static List<Entry> build() {
        List<Entry> list = new ArrayList<>();
        for (int x = -1; x <= 1; x++) {
            for (int z = 0; z <= 2; z++) {
                boolean corner = x != 0 && z != 1;
                boolean centre = x == 0 && z == 1;
                list.add(new Entry(new BlockPos(x, -1, z), corner ? PartKind.CASING : PartKind.FIREBRICK));
                if (!(x == 0 && z == 0)) {
                    list.add(new Entry(new BlockPos(x, 0, z), corner ? PartKind.CASING : centre ? PartKind.FIREBRICK : PartKind.GRATE));
                }
                list.add(new Entry(new BlockPos(x, 1, z), centre ? PartKind.FIREBRICK : PartKind.CASING));
            }
        }
        list.add(new Entry(new BlockPos(0, 2, 1), PartKind.FLUE));
        list.add(new Entry(new BlockPos(0, 3, 1), PartKind.FLUE));
        return List.copyOf(list);
    }

    public static Rotation rotation(Direction facing) {
        return switch (facing) {
            case EAST -> Rotation.CLOCKWISE_90;
            case SOUTH -> Rotation.CLOCKWISE_180;
            case WEST -> Rotation.COUNTERCLOCKWISE_90;
            default -> Rotation.NONE;
        };
    }

    public static BlockPos toWorld(BlockPos heart, Direction facing, BlockPos local) {
        return heart.offset(local.rotate(rotation(facing)));
    }

    /** Centre of the 3x3 footprint at the height of the heart. */
    public static BlockPos centre(BlockPos heart, Direction facing) {
        return toWorld(heart, facing, new BlockPos(0, 0, 1));
    }

    /** Top block of the built-in flue. */
    public static BlockPos flueTop(BlockPos heart, Direction facing) {
        return toWorld(heart, facing, new BlockPos(0, 3, 1));
    }

    public static boolean matches(BlockState state, PartKind kind) {
        return state.is(kind.block());
    }

    /** What is missing or wrong around an unformed heart; empty when the furnace can be formed. */
    public static List<Problem> check(Level level, BlockPos heart, Direction facing) {
        List<Problem> problems = new ArrayList<>();
        for (Entry e : ENTRIES) {
            BlockPos pos = toWorld(heart, facing, e.local());
            if (!matches(level.getBlockState(pos), e.kind())) problems.add(new Problem(pos, e.kind()));
        }
        return problems;
    }

    public static void form(Level level, BlockPos heart, Direction facing) {
        busy = true;
        try {
            for (Entry e : ENTRIES) {
                BlockPos pos = toWorld(heart, facing, e.local());
                level.setBlock(pos, Furnaces.PART.get().defaultBlockState().setValue(FurnacePartBlock.KIND, e.kind()),
                        Block.UPDATE_ALL);
            }
            BlockState state = level.getBlockState(heart);
            if (state.is(Furnaces.HEART.get())) {
                level.setBlock(heart, state.setValue(FurnaceHeartBlock.FORMED, true), Block.UPDATE_ALL);
            }
        } finally {
            busy = false;
        }
    }

    /**
     * Turns every formed part back into its block and the heart into an unformed heart. {@code removed} is the block
     * that was broken (left alone, it drops its own item).
     */
    public static void unform(Level level, BlockPos heart, Direction facing, @Nullable BlockPos removed) {
        if (busy) return;
        busy = true;
        try {
            for (Entry e : ENTRIES) {
                BlockPos pos = toWorld(heart, facing, e.local());
                if (pos.equals(removed)) continue;
                BlockState state = level.getBlockState(pos);
                if (state.is(Furnaces.PART.get())) {
                    level.setBlock(pos, state.getValue(FurnacePartBlock.KIND).block().defaultBlockState(), Block.UPDATE_ALL);
                }
            }
            BlockState state = level.getBlockState(heart);
            if (!heart.equals(removed) && state.is(Furnaces.HEART.get()) && state.getValue(FurnaceHeartBlock.FORMED)) {
                level.setBlock(heart, state.setValue(FurnaceHeartBlock.FORMED, false).setValue(FurnaceHeartBlock.LIT, false),
                        Block.UPDATE_ALL);
            }
        } finally {
            busy = false;
        }
    }

    public static boolean busy() {
        return busy;
    }

    /** The formed heart a part belongs to, by looking at every heart position the part could have. */
    @Nullable
    public static BlockPos findHeart(Level level, BlockPos part) {
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        for (int dy = -3; dy <= 1; dy++) {
            for (int dx = -2; dx <= 2; dx++) {
                for (int dz = -2; dz <= 2; dz++) {
                    cursor.set(part.getX() + dx, part.getY() + dy, part.getZ() + dz);
                    BlockState state = level.getBlockState(cursor);
                    if (!state.is(Furnaces.HEART.get()) || !state.getValue(FurnaceHeartBlock.FORMED)) continue;
                    Direction facing = state.getValue(FurnaceHeartBlock.FACING);
                    for (Entry e : ENTRIES) {
                        if (toWorld(cursor, facing, e.local()).equals(part)) return cursor.immutable();
                    }
                }
            }
        }
        return null;
    }

    @Nullable
    public static SettlementFurnaceBlockEntity heartOf(Level level, BlockPos part) {
        BlockPos heart = findHeart(level, part);
        if (heart == null) return null;
        BlockEntity be = level.getBlockEntity(heart);
        return be instanceof SettlementFurnaceBlockEntity furnace ? furnace : null;
    }

    /** All positions of the formed furnace, the heart included. */
    public static List<BlockPos> positions(BlockPos heart, Direction facing) {
        List<BlockPos> list = new ArrayList<>(ENTRIES.size() + 1);
        list.add(heart);
        for (Entry e : ENTRIES) list.add(toWorld(heart, facing, e.local()));
        return list;
    }
}
