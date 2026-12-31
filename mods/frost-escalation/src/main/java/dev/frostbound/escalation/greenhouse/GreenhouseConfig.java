package dev.frostbound.escalation.greenhouse;

import java.util.List;

import net.neoforged.neoforge.common.ModConfigSpec;

/**
 * Server config of the greenhouse: config/frostescalation-greenhouse-server.toml. A climate controller makes the closed
 * room it stands in a greenhouse; crops grow only there, as fast as its air, light and humidity allow.
 */
public final class GreenhouseConfig {
    public static final ModConfigSpec SPEC;

    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> VOLUME;
    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> REACH;
    public static final ModConfigSpec.ConfigValue<List<? extends Double>> SPEED;
    public static final ModConfigSpec.DoubleValue GROW_FROM, BEST_FROM, BEST_TO, HOT, FROST, HEARTH_AIR;
    public static final ModConfigSpec.DoubleValue HUMID_BASE, HUMID_WATER, WATER_PER_AIR, HEAT_DRY, HUMIDIFIER, HUMIDIFIER_AIR, SPRINKLER_HUMID;
    public static final ModConfigSpec.DoubleValue DRY_FROM, WET_FROM;
    public static final ModConfigSpec.IntValue SPRINKLER_RADIUS, SPRINKLER_DEPTH, SPRINKLER_TANK, HUMIDIFIER_TANK, HUMIDIFIER_USE;
    public static final ModConfigSpec.BooleanValue ONLY_IN_GREENHOUSES;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> UPGRADE_T2, UPGRADE_T3;

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();
        b.comment("Greenhouse: a climate controller in a closed room").push("controller");
        VOLUME = b.comment("Most air (blocks) of the greenhouse room, per tier 1, 2, 3")
                .defineList("volume", List.of(400, 1600, 6000), o -> o instanceof Integer i && i > 0);
        REACH = b.comment("How far from the controller the room may reach, per tier")
                .defineList("reach", List.of(8, 12, 16), o -> o instanceof Integer i && i > 0);
        SPEED = b.comment("Growth against an ordinary summer field when everything is right, per tier")
                .defineList("speed", List.of(0.5, 1.0, 1.5), o -> o instanceof Double d && d >= 0);
        ONLY_IN_GREENHOUSES = b.comment("Crops grow only in greenhouses (and bone meal works only there)")
                .define("onlyInGreenhouses", true);
        b.pop().push("climate");
        GROW_FROM = b.comment("Below this air temperature (Celsius) nothing grows").defineInRange("growFrom", 10.0, -50.0, 50.0);
        BEST_FROM = b.comment("Full speed from ...").defineInRange("bestFrom", 18.0, -50.0, 60.0);
        BEST_TO = b.comment("... to this temperature").defineInRange("bestTo", 26.0, -50.0, 60.0);
        HOT = b.comment("At this temperature and above growth drops to a third").defineInRange("hot", 34.0, -50.0, 80.0);
        FROST = b.comment("Below this the crops freeze and lose growth").defineInRange("frost", -5.0, -60.0, 20.0);
        HEARTH_AIR = b.comment("Air of a greenhouse that only a Cold Sweat hearth or boiler on hot fuel reaches (no furnace room)")
                .defineInRange("hearthAir", 15.0, -50.0, 60.0);
        HUMID_BASE = b.comment("Humidity (%) of a room with no water: winter air is dry").defineInRange("baseHumidity", 30.0, 0.0, 100.0);
        HUMID_WATER = b.comment("Humidity added by enough open water in the room").defineInRange("waterHumidity", 45.0, 0.0, 100.0);
        WATER_PER_AIR = b.comment("Blocks of air one block of open water keeps humid").defineInRange("airPerWater", 40.0, 1.0, 10000.0);
        HEAT_DRY = b.comment("Humidity lost per degree of air above +15 C: heating dries the air").defineInRange("heatDrying", 2.0, 0.0, 50.0);
        HUMIDIFIER = b.comment("Humidity one humidifier adds (or takes away) in a room of humidifierAir blocks or less")
                .defineInRange("humidifierStrength", 30.0, 0.0, 100.0);
        HUMIDIFIER_AIR = b.comment("Air one humidifier fully serves; in bigger rooms it does less").defineInRange("humidifierAir", 800.0, 1.0, 100000.0);
        SPRINKLER_HUMID = b.comment("Humidity a working sprinkler adds").defineInRange("sprinklerHumidity", 4.0, 0.0, 100.0);
        DRY_FROM = b.comment("Below this humidity crops grow slower").defineInRange("dryFrom", 45.0, 0.0, 100.0);
        WET_FROM = b.comment("Above this humidity crops grow slower too").defineInRange("wetFrom", 85.0, 0.0, 100.0);
        b.pop().push("devices");
        SPRINKLER_RADIUS = b.comment("Sprinkler: waters farmland this many blocks around (5 = an 11x11 square)").defineInRange("sprinklerRadius", 4, 1, 16);
        SPRINKLER_DEPTH = b.comment("... down to this many blocks below it").defineInRange("sprinklerDepth", 6, 1, 32);
        SPRINKLER_TANK = b.comment("Sprinkler water tank, mB").defineInRange("sprinklerTank", 4000, 100, 100000);
        HUMIDIFIER_TANK = b.comment("Humidifier water tank, mB").defineInRange("humidifierTank", 8000, 100, 100000);
        HUMIDIFIER_USE = b.comment("Water a humidifier uses, and a dehumidifier collects, mB per second").defineInRange("humidifierWater", 2, 0, 1000);
        b.pop().push("upgrades");
        b.comment("Items for the controller's upgrade: \"id\", \"id*count\" or \"#tag*count\"");
        UPGRADE_T2 = b.defineList("tier2", List.of("#c:ingots/copper*8", "frostescalation:grow_lamp*4", "frostbound:restored_mechanism",
                "create:mechanical_pump"), o -> o instanceof String);
        UPGRADE_T3 = b.defineList("tier3", List.of("frostbound:frost_steel*4", "frostbound:ice_lens*2", "frostbound:control_unit",
                "frostescalation:frostlight*8"), o -> o instanceof String);
        b.pop();
        SPEC = b.build();
    }

    private GreenhouseConfig() {}

    static int tier(ModConfigSpec.ConfigValue<List<? extends Integer>> v, int tier) {
        List<? extends Integer> l = v.get();
        return l.get(Math.min(Math.max(tier, 1), l.size()) - 1);
    }

    static double tierD(ModConfigSpec.ConfigValue<List<? extends Double>> v, int tier) {
        List<? extends Double> l = v.get();
        return l.get(Math.min(Math.max(tier, 1), l.size()) - 1);
    }
}
