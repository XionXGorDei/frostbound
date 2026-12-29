package dev.frostbound.escalation.heating;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

final class HeatingMenus {
    private HeatingMenus() {}

    static boolean valid(Player player, BlockPos pos, Block heart) {
        BlockState state = player.level().getBlockState(pos);
        return state.is(heart) && state.getValue(MachineHeartBlock.FORMED)
                && player.distanceToSqr(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5) <= 144;
    }
}
