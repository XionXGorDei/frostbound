package dev.frostbound.escalation.furnace;

import java.util.List;

import net.neoforged.neoforge.common.ModConfigSpec;

/**
 * Server config of the settlement furnace: config/frostescalation-furnace-server.toml (its own file, like the
 * Underfrost). Heat is in "units": a room loses U per face per degree Celsius, see docs/settlement-furnace.md.
 */
public final class FurnaceConfig {
    public static final ModConfigSpec SPEC;

    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> MAX_VOLUME;
    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> REACH;
    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> POWER;
    public static final ModConfigSpec.ConfigValue<List<? extends Double>> BURN_RATE;
    public static final ModConfigSpec.DoubleValue TARGET;
    public static final ModConfigSpec.DoubleValue AIR_CAPACITY;
    public static final ModConfigSpec.DoubleValue WALL_CAPACITY;
    public static final ModConfigSpec.IntValue WARMUP_SECONDS;
    public static final ModConfigSpec.IntValue EMBER_SECONDS;
    public static final ModConfigSpec.IntValue SCAN_INTERVAL;
    public static final ModConfigSpec.ConfigValue<List<? extends Double>> RADIANT;
    public static final ModConfigSpec.ConfigValue<List<? extends Double>> RADIANT_RADIUS;
    public static final ModConfigSpec.DoubleValue RADIANT_CAP;

    public static final ModConfigSpec.DoubleValue U_OPEN;
    public static final ModConfigSpec.DoubleValue U_LEAKY;
    public static final ModConfigSpec.DoubleValue U_THIN;
    public static final ModConfigSpec.DoubleValue U_POOR;
    public static final ModConfigSpec.DoubleValue U_STONE;
    public static final ModConfigSpec.DoubleValue U_WOOD;
    public static final ModConfigSpec.DoubleValue U_GOOD;
    public static final ModConfigSpec.DoubleValue U_EXCELLENT;
    public static final ModConfigSpec.DoubleValue U_DEEP_EXTRA;
    public static final ModConfigSpec.DoubleValue STACK_LOW;
    public static final ModConfigSpec.DoubleValue STACK_HIGH;

    public static final ModConfigSpec.DoubleValue BLIZZARD_OUTSIDE;
    public static final ModConfigSpec.DoubleValue FROST_NIGHT_OUTSIDE;
    public static final ModConfigSpec.DoubleValue BLIZZARD_OPENINGS;
    public static final ModConfigSpec.DoubleValue WINDWARD_OPENINGS;
    public static final ModConfigSpec.BooleanValue PLAYER_WEATHER_COLD;

    public static final ModConfigSpec.ConfigValue<List<? extends String>> UPGRADE_T2;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> UPGRADE_T3;

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();
        b.comment("Settlement furnace (печь поселения): a multiblock that heats the closed room around it").push("tiers");
        MAX_VOLUME = b.comment("Most air (blocks) the room may hold, per tier 1, 2, 3. Air past it counts as an opening.")
                .defineList("maxVolume", List.of(400, 1600, 6000), o -> o instanceof Integer i && i > 0);
        REACH = b.comment("How far from the furnace the room may reach, in blocks, per tier")
                .defineList("reach", List.of(10, 16, 24), o -> o instanceof Integer i && i > 0);
        POWER = b.comment("Heat output at full fire, per tier (units per second)")
                .defineList("power", List.of(3000, 9000, 24000), o -> o instanceof Integer i && i > 0);
        BURN_RATE = b.comment("Fuel used at full fire, per tier, as times a vanilla furnace (1.0 = a coal lasts 80 s).",
                        "Less heat needed, less fuel: a furnace holding a warm room burns slower.")
                .defineList("burnRate", List.of(1.0, 2.0, 4.0), o -> o instanceof Double d && d > 0);
        b.pop().push("heat");
        TARGET = b.comment("Room temperature the furnace holds, in Celsius; above it the fire is turned down")
                .defineInRange("targetCelsius", 20.0, 0.0, 40.0);
        AIR_CAPACITY = b.comment("Heat capacity of one block of air (units per degree): bigger rooms warm up slower")
                .defineInRange("airCapacity", 10.0, 0.1, 1000.0);
        WALL_CAPACITY = b.comment("Heat capacity of each wall face of the room: the walls warm up too")
                .defineInRange("wallCapacity", 10.0, 0.0, 1000.0);
        WARMUP_SECONDS = b.comment("Seconds a lit firebox needs to reach full fire").defineInRange("warmupSeconds", 20, 1, 600);
        EMBER_SECONDS = b.comment("Seconds the firebox keeps giving heat after the last fuel burnt out")
                .defineInRange("emberSeconds", 30, 1, 600);
        SCAN_INTERVAL = b.comment("Ticks between two looks at the room (walls, doors, holes)").defineInRange("scanInterval", 40, 10, 1200);
        RADIANT = b.comment("Degrees Celsius the burning body adds right at the casing, per tier, room or no room (needs",
                        "Cold Sweat). Scales with the fire and fades to nothing at radiantRadius: in hard frost it only helps.")
                .defineList("radiantCelsius", List.of(35.0, 45.0, 55.0), o -> o instanceof Double d && d >= 0);
        RADIANT_RADIUS = b.comment("Blocks from the casing where the body's heat is gone, per tier")
                .defineList("radiantRadius", List.of(5.0, 6.0, 8.0), o -> o instanceof Double d && d > 0);
        RADIANT_CAP = b.comment("The body's heat alone never warms a player above this, in Celsius")
                .defineInRange("radiantCapCelsius", 25.0, 0.0, 100.0);
        b.pop().push("insulation");
        b.comment("Heat lost through one face of the room per degree of difference. Walls several blocks thick add up",
                "like resistances (two stone layers lose half). Block tags frostescalation:insulation/* choose the class.");
        U_OPEN = b.comment("A face open to the outside air (a hole, an open door, the sky)").defineInRange("open", 30.0, 0.0, 1000.0);
        U_LEAKY = b.comment("Fences, bars, leaves, closed fence gates: air goes through").defineInRange("leaky", 8.0, 0.0, 1000.0);
        U_THIN = b.comment("Closed doors and trapdoors, glass panes").defineInRange("thin", 1.5, 0.0, 1000.0);
        U_POOR = b.comment("Glass, ice, metal blocks").defineInRange("poor", 1.0, 0.0, 1000.0);
        U_STONE = b.comment("Stone, bricks, concrete and any other solid block").defineInRange("stone", 0.4, 0.0, 1000.0);
        U_WOOD = b.comment("Planks and wooden blocks").defineInRange("wood", 0.35, 0.0, 1000.0);
        U_GOOD = b.comment("Snow, earth, logs").defineInRange("good", 0.25, 0.0, 1000.0);
        U_EXCELLENT = b.comment("Wool, carpets, hay").defineInRange("excellent", 0.1, 0.0, 1000.0);
        U_DEEP_EXTRA = b.comment("Extra resistance of solid ground behind three blocks of wall (a dugout keeps heat)")
                .defineInRange("groundResistance", 9.0, 0.0, 1000.0);
        STACK_LOW = b.comment("Openings at the floor lose this many times the heat (warm air rises)")
                .defineInRange("openingFactorFloor", 0.7, 0.0, 10.0);
        STACK_HIGH = b.comment("Openings under the ceiling lose this many times the heat")
                .defineInRange("openingFactorCeiling", 1.5, 0.0, 10.0);
        b.pop().push("weather");
        BLIZZARD_OUTSIDE = b.comment("Degrees Celsius added to the outside air during a blizzard (negative = colder)")
                .defineInRange("blizzardCelsius", -8.0, -100.0, 100.0);
        FROST_NIGHT_OUTSIDE = b.comment("Degrees Celsius added to the outside air during a Frost Night")
                .defineInRange("frostNightCelsius", -10.0, -100.0, 100.0);
        BLIZZARD_OPENINGS = b.comment("Openings and gaps lose this many times the heat in a blizzard")
                .defineInRange("blizzardOpeningFactor", 2.0, 1.0, 20.0);
        WINDWARD_OPENINGS = b.comment("... and this many times on the side the wind blows into")
                .defineInRange("windwardOpeningFactor", 3.0, 1.0, 20.0);
        PLAYER_WEATHER_COLD = b.comment("Players under the open sky feel the blizzard and Frost Night cold too (needs Cold Sweat)")
                .define("playerWeatherCold", true);
        b.pop().push("upgrades");
        b.comment("Items taken from the inventory for an upgrade: \"id\", \"id*count\" or \"#tag*count\"");
        UPGRADE_T2 = b.defineList("tier2", List.of("frostescalation:thermal_element", "frostescalation:frost_shard*4",
                "#c:ingots/brass*8"), o -> o instanceof String);
        UPGRADE_T3 = b.defineList("tier3", List.of("#c:plates/steel*8", "frostbound:heating_coil*2",
                "frostbound:restored_mechanism", "frostescalation:frost_shard*4"), o -> o instanceof String);
        b.pop();
        SPEC = b.build();
    }

    private FurnaceConfig() {}

    public static int tierValue(ModConfigSpec.ConfigValue<List<? extends Integer>> value, int tier) {
        List<? extends Integer> list = value.get();
        return list.get(Math.min(Math.max(tier, 1), list.size()) - 1);
    }

    public static double tierDouble(ModConfigSpec.ConfigValue<List<? extends Double>> value, int tier) {
        List<? extends Double> list = value.get();
        return list.get(Math.min(Math.max(tier, 1), list.size()) - 1);
    }
}
