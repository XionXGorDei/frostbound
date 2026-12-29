package dev.frostbound.escalation.heating;

import net.minecraft.world.level.block.state.BlockState;

/** A block heat pipes connect to as the start of a heat main: a heat outlet, loose or as part of a formed machine. */
public interface HeatPort {
    boolean isHeatPort(BlockState state);
}
