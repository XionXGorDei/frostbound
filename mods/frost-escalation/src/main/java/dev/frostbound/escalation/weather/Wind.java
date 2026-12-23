package dev.frostbound.escalation.weather;

import net.minecraft.util.Mth;

/**
 * Deterministic blizzard wind. Every client derives the same direction and gusts from the world day and the game time,
 * so the snow blows the same way for everyone without extra packets.
 */
public final class Wind {
    private Wind() {}

    /** Direction the wind blows towards, in radians (0 = +X, PI/2 = +Z). Fixed per day, slowly wandering. */
    public static double angle(long day, double time) {
        double base = (mix(day) & 0xFFFF) / 65536.0 * Math.PI * 2;
        return base + 0.45 * Math.sin(time / 2400.0 + day) + 0.2 * Math.sin(time / 690.0 + 1.3);
    }

    /** Gust strength 0..1: lulls and gusts every few seconds. */
    public static double gust(long day, double time) {
        double s = 0.5 + 0.3 * Math.sin(time / 71.0 + day * 0.7)
                + 0.22 * Math.sin(time / 29.3 + 1.7)
                + 0.12 * Math.sin(time / 11.1 + 0.4);
        s = Mth.clamp(s, 0.0, 1.0);
        return s * s * (3 - 2 * s);
    }

    /** Horizontal wind speed in blocks per tick (5..12 blocks per second). */
    public static double speed(double gust) {
        return 0.26 + 0.34 * gust;
    }

    private static long mix(long x) {
        x = (x ^ (x >>> 33)) * 0xff51afd7ed558ccdL;
        x = (x ^ (x >>> 33)) * 0xc4ceb9fe1a85ec53L;
        return x ^ (x >>> 33);
    }
}
