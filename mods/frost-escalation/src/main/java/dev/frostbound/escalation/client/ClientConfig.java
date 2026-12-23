package dev.frostbound.escalation.client;

import net.neoforged.neoforge.common.ModConfigSpec;

/** Client config: config/frostescalation-client.toml. Purely visual, every player tunes it for themselves. */
public final class ClientConfig {
    public static final ModConfigSpec SPEC;

    public static final ModConfigSpec.BooleanValue HUD_ENABLED;
    public static final ModConfigSpec.DoubleValue PARTICLES;
    public static final ModConfigSpec.BooleanValue SNOW_WALLS;
    public static final ModConfigSpec.BooleanValue FROST_OVERLAY;
    public static final ModConfigSpec.DoubleValue FROST_MAX;
    public static final ModConfigSpec.DoubleValue FOG_DENSITY;
    public static final ModConfigSpec.DoubleValue WIND_VOLUME;
    public static final ModConfigSpec.BooleanValue BREATH;
    public static final ModConfigSpec.BooleanValue FROST_NIGHT_ATMOSPHERE;

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();
        HUD_ENABLED = b.comment("Show the day / epoch line in the top-left corner").define("hudEnabled", true);

        b.comment("Blizzard and Frost Night visuals").translation("frostescalation.configuration.blizzard").push("blizzard");
        PARTICLES = b.comment("Blizzard particle density (1.0 = 100%), applied on top of the vanilla Particles setting")
                .translation("frostescalation.configuration.particles").defineInRange("particles", 1.0, 0.0, 2.0);
        SNOW_WALLS = b.comment("Replace vanilla snowfall with wind-driven snow walls during a blizzard")
                .translation("frostescalation.configuration.snowWalls").define("snowWalls", true);
        FROST_OVERLAY = b.comment("Frost creeping in from the screen edges (also replaces the vanilla powder snow overlay)")
                .translation("frostescalation.configuration.frostOverlay").define("frostOverlay", true);
        FROST_MAX = b.comment("Maximum opacity of the blizzard frost overlay")
                .translation("frostescalation.configuration.frostMax").defineInRange("frostMax", 0.85, 0.0, 1.0);
        FOG_DENSITY = b.comment("Blizzard fog thickness (1.0 = as designed, 0.5 = see twice as far)")
                .translation("frostescalation.configuration.fogDensity").defineInRange("fogDensity", 1.0, 0.5, 1.5);
        WIND_VOLUME = b.comment("Wind volume, on top of the Weather volume slider")
                .translation("frostescalation.configuration.windVolume").defineInRange("windVolume", 1.0, 0.0, 1.0);
        BREATH = b.comment("Breath vapour from players and living mobs in the cold")
                .translation("frostescalation.configuration.breath").define("breath", true);
        FROST_NIGHT_ATMOSPHERE = b.comment("Blue-violet fog and tint during a Frost Night")
                .translation("frostescalation.configuration.frostNightAtmosphere").define("frostNightAtmosphere", true);
        b.pop();

        SPEC = b.build();
    }

    private ClientConfig() {}
}
