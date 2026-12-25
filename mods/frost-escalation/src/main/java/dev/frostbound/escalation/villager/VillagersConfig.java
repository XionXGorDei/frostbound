package dev.frostbound.escalation.villager;

import net.neoforged.neoforge.common.ModConfigSpec;

/** Server config of the winter villagers: config/frostescalation-villagers-server.toml. */
public final class VillagersConfig {
    public static final ModConfigSpec SPEC;

    public static final ModConfigSpec.BooleanValue WINTER_TRADES;
    public static final ModConfigSpec.BooleanValue CONVERT_VANILLA_TYPES;
    public static final ModConfigSpec.IntValue RUIN_MAP_RINGS;
    public static final ModConfigSpec.IntValue SETTLEMENT_MAP_RINGS;
    public static final ModConfigSpec.IntValue SLOW_SEARCH_MS;

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();
        b.comment("Winter villagers: types, trades and maps").push("villagers");
        WINTER_TRADES = b.comment("Villagers and the wandering trader trade the goods of the winter (tables in WinterTrades.java).",
                "false gives back the trade lists of vanilla and the other mods (after /reload or a restart).")
                .define("winterTrades", true);
        CONVERT_VANILLA_TYPES = b.comment("Villagers of vanilla types (plains, snow, taiga ...) put on winter clothes when they appear:",
                "they get the winter type of the biome they stand in. Winter types of the village templates are never touched.")
                .define("convertVanillaTypes", true);
        b.pop().push("maps");
        RUIN_MAP_RINGS = b.comment("How far a ruin map looks, in rings of the ruin grid (8 chunks each): 12 = about 1.5 km.",
                "The search runs on the server thread when a cartographer gets the trade; without a ruin in range the trade falls back to another one.")
                .defineInRange("ruinRings", 12, 1, 32);
        SETTLEMENT_MAP_RINGS = b.comment("How far maps to dead villages, forts and manors look, in rings of their own placement grid",
                "(dead villages 28 chunks, forts 32, manors 80 per ring)")
                .defineInRange("settlementRings", 3, 1, 8);
        SLOW_SEARCH_MS = b.comment("Map searches slower than this are written to the log")
                .defineInRange("logSlowerThanMs", 50, 1, 60000);
        b.pop();
        SPEC = b.build();
    }

    private VillagersConfig() {}

    static boolean winterTrades() {
        return !SPEC.isLoaded() || WINTER_TRADES.get();
    }

    static boolean convertVanillaTypes() {
        return !SPEC.isLoaded() || CONVERT_VANILLA_TYPES.get();
    }

    static int ruinRings() {
        return SPEC.isLoaded() ? RUIN_MAP_RINGS.get() : 12;
    }

    static int settlementRings() {
        return SPEC.isLoaded() ? SETTLEMENT_MAP_RINGS.get() : 3;
    }

    static long slowSearchMs() {
        return SPEC.isLoaded() ? SLOW_SEARCH_MS.get() : 50;
    }
}
