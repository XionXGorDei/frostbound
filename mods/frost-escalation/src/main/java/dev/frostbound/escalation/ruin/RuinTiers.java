package dev.frostbound.escalation.ruin;

import dev.frostbound.escalation.Config;
import net.neoforged.neoforge.common.ModConfigSpec;

/** Distance bands from the world centre. Read during world generation, so it falls back to defaults before the config loads. */
public final class RuinTiers {
    private RuinTiers() {}

    public static boolean inBand(int tier, int x, int z) {
        double d = Math.hypot(x - get(Config.RUIN_CENTER_X, 0), z - get(Config.RUIN_CENTER_Z, 0));
        int t1 = get(Config.RUIN_T1_START, 150);
        int t2 = get(Config.RUIN_T2_START, 700);
        int t3 = get(Config.RUIN_T3_START, 2200);
        return switch (tier) {
            case 1 -> d >= t1 && d < t2;
            case 2 -> d >= t2 && d < t3;
            default -> d >= t3;
        };
    }

    private static int get(ModConfigSpec.IntValue value, int fallback) {
        try {
            return value.get();
        } catch (IllegalStateException notLoaded) {
            return fallback;
        }
    }
}
