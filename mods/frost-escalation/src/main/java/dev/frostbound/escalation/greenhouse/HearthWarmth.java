package dev.frostbound.escalation.greenhouse;

import java.util.List;
import java.util.function.BiFunction;
import java.util.function.BiPredicate;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.Level;

/**
 * Whether a Cold Sweat hearth (or boiler) burning hot fuel reaches one of these cells. Such a greenhouse has
 * GreenhouseConfig.HEARTH_AIR of air: food from the first days, before the settlement furnace. furnace.compat.
 * ColdSweatCompat sets the test when Cold Sweat is installed; without it nothing counts.
 */
public final class HearthWarmth {
    private static BiPredicate<Level, List<BlockPos>> test = (level, cells) -> false;
    private static BiFunction<Level, List<BlockPos>, String> describe = (level, cells) -> "no Cold Sweat";

    private HearthWarmth() {}

    public static void use(BiPredicate<Level, List<BlockPos>> hearthReaches, BiFunction<Level, List<BlockPos>, String> hearthsNear) {
        test = hearthReaches;
        describe = hearthsNear;
    }

    /** For /frost greenhouse info: the hearths near these cells and why each does or does not count. */
    static String describe(Level level, List<BlockPos> cells) {
        return cells.isEmpty() ? "-" : describe.apply(level, cells);
    }

    static boolean reaches(Level level, List<BlockPos> cells) {
        return !cells.isEmpty() && test.test(level, cells);
    }
}
