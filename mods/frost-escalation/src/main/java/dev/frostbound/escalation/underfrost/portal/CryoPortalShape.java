package dev.frostbound.escalation.underfrost.portal;

import java.util.Optional;

import javax.annotation.Nullable;

import dev.frostbound.escalation.underfrost.UnderfrostBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.state.BlockState;

/**
 * A cryo frame rectangle, found the way vanilla's PortalShape finds an obsidian one: interior 2..21 wide and 3..21
 * tall, either horizontal axis, corners optional. Only cryo frame blocks count, so obsidian never lights this portal.
 */
public final class CryoPortalShape {
    private static final int MIN_WIDTH = 2;
    public static final int MAX_WIDTH = 21;
    private static final int MIN_HEIGHT = 3;
    public static final int MAX_HEIGHT = 21;

    private final LevelAccessor level;
    private final Direction.Axis axis;
    private final Direction rightDir;
    private int portalBlocks;
    @Nullable
    private BlockPos bottomLeft;
    private int height;
    private final int width;

    public static Optional<CryoPortalShape> findEmpty(LevelAccessor level, BlockPos pos, Direction.Axis preferred) {
        CryoPortalShape shape = new CryoPortalShape(level, pos, preferred);
        if (shape.isValid() && shape.portalBlocks == 0) return Optional.of(shape);
        Direction.Axis other = preferred == Direction.Axis.X ? Direction.Axis.Z : Direction.Axis.X;
        shape = new CryoPortalShape(level, pos, other);
        return shape.isValid() && shape.portalBlocks == 0 ? Optional.of(shape) : Optional.empty();
    }

    public CryoPortalShape(LevelAccessor level, BlockPos pos, Direction.Axis axis) {
        this.level = level;
        this.axis = axis;
        this.rightDir = axis == Direction.Axis.X ? Direction.WEST : Direction.SOUTH;
        this.bottomLeft = calculateBottomLeft(pos);
        if (this.bottomLeft == null) {
            this.bottomLeft = pos;
            this.width = 1;
            this.height = 1;
        } else {
            this.width = calculateWidth();
            if (this.width > 0) this.height = calculateHeight();
        }
    }

    private static boolean isFrame(BlockState state) {
        return state.is(UnderfrostBlocks.CRYO_FRAME.get());
    }

    private static boolean isEmpty(BlockState state) {
        return state.isAir() || state.is(UnderfrostBlocks.UNDERFROST_PORTAL.get()) || state.canBeReplaced() && state.getFluidState().isEmpty();
    }

    @Nullable
    private BlockPos calculateBottomLeft(BlockPos pos) {
        int floor = Math.max(level.getMinBuildHeight(), pos.getY() - MAX_HEIGHT);
        while (pos.getY() > floor && isEmpty(level.getBlockState(pos.below()))) pos = pos.below();
        Direction left = rightDir.getOpposite();
        int distance = distanceUntilEdgeAboveFrame(pos, left) - 1;
        return distance < 0 ? null : pos.relative(left, distance);
    }

    private int calculateWidth() {
        int w = distanceUntilEdgeAboveFrame(bottomLeft, rightDir);
        return w >= MIN_WIDTH && w <= MAX_WIDTH ? w : 0;
    }

    private int distanceUntilEdgeAboveFrame(BlockPos pos, Direction direction) {
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        for (int i = 0; i <= MAX_WIDTH; i++) {
            cursor.set(pos).move(direction, i);
            BlockState state = level.getBlockState(cursor);
            if (!isEmpty(state)) {
                return isFrame(state) ? i : 0;
            }
            if (!isFrame(level.getBlockState(cursor.move(Direction.DOWN)))) break;
        }
        return 0;
    }

    private int calculateHeight() {
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        int h = distanceUntilTop(cursor);
        return h >= MIN_HEIGHT && h <= MAX_HEIGHT && hasTopFrame(cursor, h) ? h : 0;
    }

    private boolean hasTopFrame(BlockPos.MutableBlockPos cursor, int top) {
        for (int i = 0; i < width; i++) {
            cursor.set(bottomLeft).move(Direction.UP, top).move(rightDir, i);
            if (!isFrame(level.getBlockState(cursor))) return false;
        }
        return true;
    }

    private int distanceUntilTop(BlockPos.MutableBlockPos cursor) {
        for (int i = 0; i < MAX_HEIGHT; i++) {
            cursor.set(bottomLeft).move(Direction.UP, i).move(rightDir, -1);
            if (!isFrame(level.getBlockState(cursor))) return i;
            cursor.set(bottomLeft).move(Direction.UP, i).move(rightDir, width);
            if (!isFrame(level.getBlockState(cursor))) return i;
            for (int j = 0; j < width; j++) {
                cursor.set(bottomLeft).move(Direction.UP, i).move(rightDir, j);
                BlockState state = level.getBlockState(cursor);
                if (!isEmpty(state)) return i;
                if (state.is(UnderfrostBlocks.UNDERFROST_PORTAL.get())) portalBlocks++;
            }
        }
        return MAX_HEIGHT;
    }

    public boolean isValid() {
        return bottomLeft != null && width >= MIN_WIDTH && width <= MAX_WIDTH && height >= MIN_HEIGHT && height <= MAX_HEIGHT;
    }

    public boolean isComplete() {
        return isValid() && portalBlocks == width * height;
    }

    public int area() {
        return width * height;
    }

    public void createPortalBlocks() {
        BlockState portal = UnderfrostBlocks.UNDERFROST_PORTAL.get().defaultBlockState().setValue(UnderfrostPortalBlock.AXIS, axis);
        BlockPos.betweenClosed(bottomLeft, bottomLeft.relative(Direction.UP, height - 1).relative(rightDir, width - 1))
                .forEach(p -> level.setBlock(p, portal, 18));
    }

    public BlockPos center() {
        return bottomLeft.relative(Direction.UP, height / 2).relative(rightDir, width / 2);
    }
}
