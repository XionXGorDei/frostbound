package dev.frostbound.escalation.heating;

import java.util.List;

import net.neoforged.neoforge.common.ModConfigSpec;

/**
 * Server config of the heating network: config/frostescalation-heating-server.toml. The boiler house (furnace II) and
 * the thaw reactor (furnace III) heat rooms only through heat pipes and radiators. Heat is in the same units as the
 * settlement furnace (frostescalation-furnace-server.toml): a room loses U per face per degree.
 */
public final class HeatingConfig {
    public static final ModConfigSpec SPEC;

    public static final ModConfigSpec.DoubleValue RADIATOR_POWER;
    public static final ModConfigSpec.IntValue RADIATOR_VOLUME;
    public static final ModConfigSpec.IntValue RADIATOR_REACH;
    public static final ModConfigSpec.DoubleValue BARE_LOSS;
    public static final ModConfigSpec.DoubleValue INSULATED_LOSS;

    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> BOILER_POWER;
    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> BOILER_HEAT_PER_COAL;
    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> BOILER_RADIATORS;
    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> BOILER_PIPE;
    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> BOILER_ROOM_VOLUME;
    public static final ModConfigSpec.ConfigValue<List<? extends Double>> BOILER_RADIANT;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> BOILER_FLUIDS;
    public static final ModConfigSpec.IntValue BOILER_TANK;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> BOILER_UPGRADE_T2;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> BOILER_UPGRADE_T3;

    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> REACTOR_POWER;
    public static final ModConfigSpec.DoubleValue REACTOR_FE_PER_HEAT;
    public static final ModConfigSpec.IntValue REACTOR_ENERGY;
    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> REACTOR_NITROGEN;
    public static final ModConfigSpec.DoubleValue REACTOR_DRY_FACTOR;
    public static final ModConfigSpec.IntValue REACTOR_TANK;
    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> REACTOR_RADIATORS;
    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> REACTOR_PIPE;
    public static final ModConfigSpec.IntValue REACTOR_WARMUP;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> REACTOR_UPGRADE_T2;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> REACTOR_UPGRADE_T3;

    public static final ModConfigSpec.IntValue CONDENSER_RATE;
    public static final ModConfigSpec.IntValue CONDENSER_FE;
    public static final ModConfigSpec.DoubleValue CONDENSER_START;
    public static final ModConfigSpec.DoubleValue CONDENSER_FULL;
    public static final ModConfigSpec.IntValue CONDENSER_TANK;

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();
        b.comment("Heat pipes and radiators: how furnace II and III heat rooms").push("network");
        RADIATOR_POWER = b.comment("Most heat one radiator gives its room (units per second). Big rooms need several.")
                .defineInRange("radiatorPower", 6000.0, 1.0, 1_000_000.0);
        RADIATOR_VOLUME = b.comment("Most air (blocks) of the room around one radiator").defineInRange("radiatorRoomVolume", 3000, 1, 100_000);
        RADIATOR_REACH = b.comment("How far from the radiator its room may reach").defineInRange("radiatorReach", 16, 1, 64);
        BARE_LOSS = b.comment("Share of the heat a bare copper heat pipe loses per block").defineInRange("bareLoss", 0.01, 0.0, 1.0);
        INSULATED_LOSS = b.comment("... and an insulated (felt) one").defineInRange("insulatedLoss", 0.001, 0.0, 1.0);
        b.pop().push("boiler");
        BOILER_POWER = b.comment("Furnace II, the boiler house: heat at full fire per tier (units per second)")
                .defineList("power", List.of(20000, 40000, 80000), o -> o instanceof Integer i && i > 0);
        BOILER_HEAT_PER_COAL = b.comment("Heat out of one coal per tier (the settlement furnace T1 gets 240000)")
                .defineList("heatPerCoal", List.of(600000, 720000, 900000), o -> o instanceof Integer i && i > 0);
        BOILER_RADIATORS = b.comment("Radiators one boiler can feed, per tier (its own room comes on top)")
                .defineList("radiators", List.of(2, 4, 7), o -> o instanceof Integer i && i >= 0);
        BOILER_PIPE = b.comment("Longest heat main, in pipe blocks, per tier")
                .defineList("pipeLength", List.of(32, 64, 128), o -> o instanceof Integer i && i > 0);
        BOILER_ROOM_VOLUME = b.comment("Most air of the boiler's own room, per tier")
                .defineList("roomVolume", List.of(1600, 3200, 6000), o -> o instanceof Integer i && i > 0);
        BOILER_RADIANT = b.comment("Degrees the burning boiler adds right at its casing, per tier (fades to nothing at 7 blocks)")
                .defineList("radiantCelsius", List.of(45.0, 55.0, 65.0), o -> o instanceof Double d && d >= 0);
        BOILER_FLUIDS = b.comment("Liquid fuels: \"fluid id=burn ticks per bucket\" (a coal is 1600)")
                .defineList("liquidFuels", List.of("immersiveengineering:creosote=800", "immersiveengineering:plantoil=1600",
                        "immersiveengineering:ethanol=3200", "immersiveengineering:biodiesel=6400", "minecraft:lava=20000"),
                        o -> o instanceof String);
        BOILER_TANK = b.comment("Liquid fuel tank, mB").defineInRange("tank", 8000, 1000, 1_000_000);
        b.comment("Upgrade costs: \"id\", \"id*count\" or \"#tag*count\"");
        BOILER_UPGRADE_T2 = b.defineList("upgradeTier2", List.of("#c:ingots/brass*8", "create:precision_mechanism*2",
                "frostescalation:frost_shard*4", "frostbound:felt*16"), o -> o instanceof String);
        BOILER_UPGRADE_T3 = b.defineList("upgradeTier3", List.of("frostescalation:frost_core", "frostbound:frost_steel*4",
                "#c:plates/steel*8", "frostbound:control_unit*2"), o -> o instanceof String);
        b.pop().push("reactor");
        REACTOR_POWER = b.comment("Furnace III, the thaw reactor: heat at full power per tier (units per second)")
                .defineList("power", List.of(60000, 100000, 150000), o -> o instanceof Integer i && i > 0);
        REACTOR_FE_PER_HEAT = b.comment("Energy (FE) per unit of heat").defineInRange("fePerHeat", 1.0, 0.0, 1000.0);
        REACTOR_ENERGY = b.comment("Energy buffer, FE").defineInRange("energyCapacity", 2_000_000, 1000, Integer.MAX_VALUE);
        REACTOR_NITROGEN = b.comment("Liquid nitrogen cooling the coils at full power, mB per second, per tier")
                .defineList("nitrogenPerSecond", List.of(2, 4, 8), o -> o instanceof Integer i && i >= 0);
        REACTOR_DRY_FACTOR = b.comment("Share of the power left without nitrogen").defineInRange("dryFactor", 0.5, 0.0, 1.0);
        REACTOR_TANK = b.comment("Nitrogen tank, mB").defineInRange("tank", 16000, 1000, 1_000_000);
        REACTOR_RADIATORS = b.comment("Radiators one reactor can feed, per tier")
                .defineList("radiators", List.of(10, 16, 24), o -> o instanceof Integer i && i >= 0);
        REACTOR_PIPE = b.comment("Longest heat main, in pipe blocks, per tier")
                .defineList("pipeLength", List.of(64, 128, 256), o -> o instanceof Integer i && i > 0);
        REACTOR_WARMUP = b.comment("Seconds the core needs to reach full power").defineInRange("warmupSeconds", 60, 1, 3600);
        REACTOR_UPGRADE_T2 = b.defineList("upgradeTier2", List.of("frostescalation:relic_ice*4", "mekanism:elite_control_circuit*2",
                "frostescalation:frostlight*8"), o -> o instanceof String);
        REACTOR_UPGRADE_T3 = b.defineList("upgradeTier3", List.of("frostescalation:frost_core", "mekanism:ultimate_control_circuit*2",
                "frostbound:ice_lens*4", "frostbound:frost_steel*8"), o -> o instanceof String);
        b.pop().push("condenser");
        CONDENSER_RATE = b.comment("Cryo condenser: liquid nitrogen out of the air at full cold, mB per second")
                .defineInRange("rate", 20, 1, 10_000);
        CONDENSER_FE = b.comment("Energy it takes while working, FE per tick").defineInRange("energyPerTick", 400, 0, 1_000_000);
        CONDENSER_START = b.comment("It starts to work below this outside temperature, Celsius").defineInRange("startCelsius", -5.0, -100.0, 50.0);
        CONDENSER_FULL = b.comment("... and works at full speed at or below this one").defineInRange("fullCelsius", -40.0, -200.0, 50.0);
        CONDENSER_TANK = b.comment("Its tank, mB").defineInRange("tank", 8000, 1000, 1_000_000);
        b.pop();
        SPEC = b.build();
    }

    private HeatingConfig() {}

    public static int tier(ModConfigSpec.ConfigValue<List<? extends Integer>> value, int tier) {
        List<? extends Integer> list = value.get();
        return list.get(Math.min(Math.max(tier, 1), list.size()) - 1);
    }

    public static double tierD(ModConfigSpec.ConfigValue<List<? extends Double>> value, int tier) {
        List<? extends Double> list = value.get();
        return list.get(Math.min(Math.max(tier, 1), list.size()) - 1);
    }
}
