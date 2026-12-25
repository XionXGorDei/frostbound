package dev.frostbound.escalation.underfrost.portal;

import java.util.Comparator;
import java.util.Optional;

import dev.frostbound.escalation.underfrost.Underfrost;
import dev.frostbound.escalation.underfrost.UnderfrostBlocks;
import net.minecraft.BlockUtil;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Vec3i;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.entity.ai.village.poi.PoiRecord;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.border.WorldBorder;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Finds the portal on the other side, or builds one: vanilla's PortalForcer with cryo frame blocks. In the Underfrost it
 * searches a wider area for dry ground, and when there is none (open nitrogen sea) it raises a small permafrost islet.
 */
public final class UnderfrostPortalForcer {
    private final ServerLevel level;

    public UnderfrostPortalForcer(ServerLevel level) {
        this.level = level;
    }

    public Optional<BlockPos> findClosestPortalPosition(BlockPos exit, boolean intoUnderfrost, WorldBorder border) {
        PoiManager poi = level.getPoiManager();
        int radius = intoUnderfrost ? 16 : 128;
        poi.ensureLoadedAndValid(level, exit, radius);
        return poi.getInSquare(p -> p.is(UnderfrostBlocks.PORTAL_POI.getKey()), exit, radius, PoiManager.Occupancy.ANY)
                .map(PoiRecord::getPos)
                .filter(border::isWithinBounds)
                .filter(p -> level.getBlockState(p).hasProperty(BlockStateProperties.HORIZONTAL_AXIS)
                        && level.getBlockState(p).is(UnderfrostBlocks.UNDERFROST_PORTAL.get()))
                .min(Comparator.<BlockPos>comparingDouble(p -> p.distSqr(exit)).thenComparingInt(Vec3i::getY));
    }

    public Optional<BlockUtil.FoundRectangle> createPortal(BlockPos pos, Direction.Axis axis) {
        boolean underfrost = Underfrost.is(level);
        Direction direction = Direction.get(Direction.AxisDirection.POSITIVE, axis);
        double best = -1.0;
        BlockPos bestPos = null;
        double fallback = -1.0;
        BlockPos fallbackPos = null;
        WorldBorder border = level.getWorldBorder();
        int top = Math.min(level.getMaxBuildHeight(), level.getMinBuildHeight() + level.getLogicalHeight()) - 1;
        BlockPos.MutableBlockPos cursor = pos.mutable();
        int searchRadius = underfrost ? 24 : 16;

        for (BlockPos.MutableBlockPos column : BlockPos.spiralAround(pos, searchRadius, Direction.EAST, Direction.SOUTH)) {
            int surface = Math.min(top, level.getHeight(Heightmap.Types.MOTION_BLOCKING, column.getX(), column.getZ()));
            if (!border.isWithinBounds(column) || !border.isWithinBounds(column.move(direction, 1))) continue;
            column.move(direction.getOpposite(), 1);
            for (int y = surface; y >= level.getMinBuildHeight(); y--) {
                column.setY(y);
                if (!canReplace(column)) continue;
                int airTop = y;
                while (y > level.getMinBuildHeight() && canReplace(column.move(Direction.DOWN))) y--;
                if (y + 4 > top) continue;
                int gap = airTop - y;
                if (gap > 0 && gap < 3) continue;
                column.setY(y);
                if (!canHostFrame(column, cursor, direction, 0)) continue;
                double d = pos.distSqr(column);
                if (canHostFrame(column, cursor, direction, -1) && canHostFrame(column, cursor, direction, 1) && (best == -1.0 || best > d)) {
                    best = d;
                    bestPos = column.immutable();
                }
                if (best == -1.0 && (fallback == -1.0 || fallback > d)) {
                    fallback = d;
                    fallbackPos = column.immutable();
                }
            }
        }
        if (best == -1.0 && fallback != -1.0) {
            bestPos = fallbackPos;
            best = fallback;
        }

        if (best == -1.0) {
            int low = underfrost ? level.getSeaLevel() + 3 : Math.max(level.getMinBuildHeight() + 1, 70);
            int high = top - 9;
            if (high < low) return Optional.empty();
            bestPos = border.clampToBounds(new BlockPos(pos.getX() - direction.getStepX(), Mth.clamp(pos.getY(), low, high),
                    pos.getZ() - direction.getStepZ()));
            Direction side = direction.getClockWise();
            BlockState floor = UnderfrostBlocks.PERMAFROST.get().defaultBlockState();
            int reach = underfrost ? 2 : 1;
            for (int across = -reach; across <= reach; across++) {
                for (int along = -1; along < 3; along++) {
                    for (int up = -1; up < 3; up++) {
                        cursor.setWithOffset(bestPos, along * direction.getStepX() + across * side.getStepX(), up,
                                along * direction.getStepZ() + across * side.getStepZ());
                        level.setBlockAndUpdate(cursor, up < 0 ? floor : Blocks.AIR.defaultBlockState());
                    }
                }
            }
        }

        BlockState frame = UnderfrostBlocks.CRYO_FRAME.get().defaultBlockState();
        for (int along = -1; along < 3; along++) {
            for (int up = -1; up < 4; up++) {
                if (along == -1 || along == 2 || up == -1 || up == 3) {
                    cursor.setWithOffset(bestPos, along * direction.getStepX(), up, along * direction.getStepZ());
                    level.setBlock(cursor, frame, 3);
                }
            }
        }
        BlockState portal = UnderfrostBlocks.UNDERFROST_PORTAL.get().defaultBlockState().setValue(UnderfrostPortalBlock.AXIS, axis);
        for (int along = 0; along < 2; along++) {
            for (int up = 0; up < 3; up++) {
                cursor.setWithOffset(bestPos, along * direction.getStepX(), up, along * direction.getStepZ());
                level.setBlock(cursor, portal, 18);
            }
        }
        return Optional.of(new BlockUtil.FoundRectangle(bestPos.immutable(), 2, 3));
    }

    private boolean canReplace(BlockPos.MutableBlockPos pos) {
        BlockState state = level.getBlockState(pos);
        return state.canBeReplaced() && state.getFluidState().isEmpty();
    }

    private boolean canHostFrame(BlockPos origin, BlockPos.MutableBlockPos cursor, Direction direction, int offset) {
        Direction side = direction.getClockWise();
        for (int along = -1; along < 3; along++) {
            for (int up = -1; up < 4; up++) {
                cursor.setWithOffset(origin, direction.getStepX() * along + side.getStepX() * offset, up,
                        direction.getStepZ() * along + side.getStepZ() * offset);
                if (up < 0 && !level.getBlockState(cursor).isSolid()) return false;
                if (up >= 0 && !canReplace(cursor)) return false;
            }
        }
        return true;
    }
}
