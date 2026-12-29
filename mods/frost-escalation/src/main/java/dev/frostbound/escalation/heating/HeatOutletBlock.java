package dev.frostbound.escalation.heating;

import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/** A heat outlet: a flange heat pipes join. Built into the boiler (both ends of the drum) and the reactor (its back). */
public class HeatOutletBlock extends Block implements HeatPort {
    public HeatOutletBlock(Properties properties) {
        super(properties);
    }

    @Override
    public boolean isHeatPort(BlockState state) {
        return true;
    }
}
