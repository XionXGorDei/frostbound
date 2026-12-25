package dev.frostbound.escalation.underfrost;

import net.neoforged.neoforge.common.ModConfigSpec;

/** Server config of the Underfrost: config/frostescalation-underfrost-server.toml (a separate file from the main one). */
public final class UnderfrostConfig {
    public static final ModConfigSpec SPEC;

    public static final ModConfigSpec.BooleanValue CLOSE_NETHER;
    public static final ModConfigSpec.DoubleValue NITROGEN_DAMAGE;
    public static final ModConfigSpec.BooleanValue WATER_FREEZES;
    public static final ModConfigSpec.IntValue GEYSER_MIN_IDLE;
    public static final ModConfigSpec.IntValue GEYSER_MAX_IDLE;
    public static final ModConfigSpec.DoubleValue GEYSER_LAUNCH;
    public static final ModConfigSpec.IntValue GEYSER_HEIGHT;

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();
        b.comment("Underfrost (Нижняя Стужа) dimension").push("underfrost");
        CLOSE_NETHER = b.comment("Obsidian portals no longer light and nobody travels to the Nether (operators in creative still can).",
                "Its resources come from the Underfrost instead: cryo quartz, frostlight, frozen blazes, relic ice.")
                .define("closeNetherPortal", true);
        NITROGEN_DAMAGE = b.comment("Damage per second while inside liquid nitrogen (2.0 = one heart); it also freezes fully")
                .defineInRange("nitrogenDamagePerSecond", 3.0, 0.0, 100.0);
        WATER_FREEZES = b.comment("Water placed in the Underfrost (buckets, melting ice, pumps) turns to ice at once")
                .define("waterFreezes", true);
        b.pop().push("geysers");
        GEYSER_MIN_IDLE = b.comment("Quiet time between eruptions, in seconds").defineInRange("minIdleSeconds", 6, 1, 600);
        GEYSER_MAX_IDLE = b.defineInRange("maxIdleSeconds", 14, 1, 600);
        GEYSER_LAUNCH = b.comment("Upward speed given to anything in an erupting column (0.75 = thrown about 13 blocks up)")
                .defineInRange("launchSpeed", 0.75, 0.0, 5.0);
        GEYSER_HEIGHT = b.comment("Height of the eruption column in blocks").defineInRange("columnHeight", 10, 2, 48);
        b.pop();
        SPEC = b.build();
    }

    private UnderfrostConfig() {}
}
