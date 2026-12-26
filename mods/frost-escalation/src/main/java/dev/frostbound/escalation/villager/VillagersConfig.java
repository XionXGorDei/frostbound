package dev.frostbound.escalation.villager;

import java.util.List;

import net.neoforged.neoforge.common.ModConfigSpec;

/** Server config of the winter villagers: config/frostescalation-villagers-server.toml. */
public final class VillagersConfig {
    public static final ModConfigSpec SPEC;

    public static final ModConfigSpec.BooleanValue WINTER_TRADES;
    public static final ModConfigSpec.BooleanValue CONVERT_VANILLA_TYPES;
    public static final ModConfigSpec.IntValue RUIN_MAP_RINGS;
    public static final ModConfigSpec.IntValue SETTLEMENT_MAP_RINGS;
    public static final ModConfigSpec.IntValue SLOW_SEARCH_MS;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> NEVER_SELL;

    /** Goods that skip a tier of the pack: no villager of any mod sells them (they may still buy them). */
    private static final List<String> NEVER_SELL_DEFAULT = List.of(
            // frost cores and the Underfrost, and the Nether goods that moved there
            "frostescalation:frost_core", "frostescalation:frost_shard", "frostescalation:cryo_frame", "frostescalation:cryo_igniter",
            "frostescalation:relic_ice", "frostescalation:frozen_blaze", "frostescalation:cryo_quartz_ore", "frostescalation:frostlight",
            "frostescalation:frost_crystal", "frostescalation:frost_crystal_cluster", "frostescalation:liquid_nitrogen_bucket",
            "minecraft:quartz", "minecraft:quartz_block", "minecraft:glowstone", "minecraft:glowstone_dust", "minecraft:blaze_rod",
            "minecraft:blaze_powder", "minecraft:netherite_scrap", "minecraft:netherite_ingot", "minecraft:netherite_upgrade_smithing_template",
            "minecraft:ghast_tear", "minecraft:wither_skeleton_skull", "minecraft:nether_wart",
            // parts of the higher chains and the frost chain
            "frostbound:control_unit", "frostbound:restored_board", "frostbound:frost_dust", "frostbound:frost_steel", "frostbound:ice_lens",
            // Immersive Engineering pieces whose recipes the pack ties to Create parts or frost shards
            "immersiveengineering:tesla_coil", "immersiveengineering:turret_gun", "immersiveengineering:turret_chem",
            "immersiveengineering:railgun", "immersiveengineering:component_iron", "immersiveengineering:component_steel",
            "immersiveengineering:light_engineering", "immersiveengineering:heavy_engineering", "immersiveengineering:sample_drill",
            // AE2: fluix needs quartz from the Underfrost, the inscriber presses are found in meteorites
            "ae2:fluix_crystal", "ae2:fluix_block", "ae2:controller", "#ae2:inscriber_presses", "megacells:accumulation_processor_press",
            // Ice and Fire: drops of creatures that live only in the Underfrost or not at all in the pack
            "iceandfire:dragonbone", "iceandfire:fire_dragon_flesh", "iceandfire:ice_dragon_flesh", "iceandfire:lightning_dragon_flesh",
            "iceandfire:sea_serpent_fang", "iceandfire:hydra_fang", "iceandfire:troll_tusk", "iceandfire:stymphalian_bird_feather",
            "iceandfire:pixie_dust", "iceandfire:shiny_scales");

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();
        b.comment("Winter villagers: types, trades and maps").push("villagers");
        WINTER_TRADES = b.comment("Villagers and the wandering trader trade the goods of the winter (tables in WinterTrades.java).",
                "false gives back the trade lists of vanilla and the other mods (after /reload or a restart).")
                .define("winterTrades", true);
        CONVERT_VANILLA_TYPES = b.comment("Villagers of vanilla types (plains, snow, taiga ...) put on winter clothes when they appear:",
                "they get the winter type of the biome they stand in. Winter types of the village templates are never touched.")
                .define("convertVanillaTypes", true);
        NEVER_SELL = b.comment("Items no villager sells, whatever mod added the trade (the professions of Immersive Engineering, AE2,",
                "Ice and Fire ...): frost cores, Underfrost goods, parts that would skip a tier. Buying them stays possible.",
                "Item ids or #tags; checked when a villager makes its offers.")
                .defineListAllowEmpty("neverSell", NEVER_SELL_DEFAULT, () -> "", o -> o instanceof String);
        b.pop().push("maps");
        RUIN_MAP_RINGS = b.comment("How far a ruin map looks at most, in rings of the ruin grid (8 chunks each): 12 = about 1.5 km.",
                "The search runs on a background thread; until it is done the trade shows a map that is still being drawn.")
                .defineInRange("ruinRings", 12, 1, 32);
        SETTLEMENT_MAP_RINGS = b.comment("How far maps to dead villages, forts and manors look, in rings of their own placement grid",
                "(dead villages 28 chunks, forts 32, manors 80 per ring). Without a target in reach the map leads to the nearest old ruin.")
                .defineInRange("settlementRings", 4, 1, 8);
        SLOW_SEARCH_MS = b.comment("Background map searches slower than this are written to the log")
                .defineInRange("logSlowerThanMs", 2000, 1, 600000);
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
        return SPEC.isLoaded() ? SETTLEMENT_MAP_RINGS.get() : 4;
    }

    static long slowSearchMs() {
        return SPEC.isLoaded() ? SLOW_SEARCH_MS.get() : 2000;
    }

    static List<? extends String> neverSell() {
        return SPEC.isLoaded() ? NEVER_SELL.get() : NEVER_SELL_DEFAULT;
    }
}
