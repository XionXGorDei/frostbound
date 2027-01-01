package dev.frostbound.escalation.heating;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.Level;

/**
 * The block entity of a multiblock heart (a heat source, the snow melter, the weather station...): what the heart and
 * part blocks ask of it when the machine is clicked, formed or taken apart.
 */
public interface FormedMachine {
    /** Opens the machine's window. */
    void open(ServerPlayer player);

    /** The blocks around the heart have just become the machine. */
    default void onFormed() {}

    /** The heart is being removed: spill what it holds. */
    default void dropContents(Level level, BlockPos pos) {}

    /** The machine is gone or taken apart: drop whatever it registered in the world (rooms, zones). */
    default void forget() {}

    /** The whole formed machine, for the renderer's culling; null = just the heart. */
    default net.minecraft.world.phys.AABB renderBox() {
        return null;
    }

    /** Tier 1..3, for the renderer. */
    default int tier() {
        return 1;
    }
}
