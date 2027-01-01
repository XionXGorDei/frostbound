package dev.frostbound.escalation.station;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Item;
import net.neoforged.neoforge.common.ModConfigSpec;

/** Server config of the station machines: config/frostescalation-station-server.toml. Design: docs/stations.md. */
public final class StationConfig {
    public static final ModConfigSpec SPEC;

    public static final ModConfigSpec.IntValue MELTER_TANK, MELTER_SNOW;
    public static final ModConfigSpec.DoubleValue MELTER_FIRE, MELTER_RATE, MELTER_COLLECT, MELTER_COLLECT_BLIZZARD;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> MELTER_YIELDS;
    public static final ModConfigSpec.IntValue WEATHER_WARN_AHEAD, WEATHER_WARN_RADIUS, WEATHER_NIGHT_AHEAD;

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();
        b.comment("Snow melter: snow and ice in, water out").push("melter");
        MELTER_TANK = b.comment("Water tank, mB").defineInRange("tank", 16000, 1000, 1000000);
        MELTER_SNOW = b.comment("Snow the hopper holds, mB of water it will give").defineInRange("snowHopper", 12000, 1000, 1000000);
        MELTER_FIRE = b.comment("Temperature of the vat over a burning firebox, C").defineInRange("fireTemperature", 60.0, 1.0, 500.0);
        MELTER_RATE = b.comment("Water melted per second at fireTemperature, mB; a warm room melts slower, in proportion")
                .defineInRange("meltPerSecond", 50.0, 0.0, 100000.0);
        MELTER_COLLECT = b.comment("Snow caught per second by the open hopper while it snows, mB").defineInRange("collectSnow", 2.0, 0.0, 10000.0);
        MELTER_COLLECT_BLIZZARD = b.comment("... and in a blizzard").defineInRange("collectBlizzard", 20.0, 0.0, 10000.0);
        MELTER_YIELDS = b.comment("What goes into the hopper: \"item=mB of water\"")
                .defineList("yields", List.of("minecraft:snowball=125", "minecraft:snow=62", "minecraft:snow_block=500", "minecraft:ice=1000",
                        "minecraft:packed_ice=9000"), o -> o instanceof String s && s.contains("="));
        b.pop().push("weather");
        WEATHER_WARN_AHEAD = b.comment("Players near a weather station are warned this many ticks before a blizzard (1000 = an hour)")
                .defineInRange("warnAheadTicks", 2400, 0, 48000);
        WEATHER_NIGHT_AHEAD = b.comment("... and this many ticks before the Frost Night").defineInRange("nightWarnAheadTicks", 6000, 0, 96000);
        WEATHER_WARN_RADIUS = b.comment("How far from the station players hear its warnings, blocks").defineInRange("warnRadius", 96, 0, 1024);
        b.pop();
        SPEC = b.build();
    }

    private StationConfig() {}

    private static List<? extends String> cachedList;
    private static Map<Item, Integer> cachedYields = Map.of();

    /** Water one item of snow or ice gives in the melter, 0 if it is not snow. */
    public static int yield(Item item) {
        List<? extends String> list = MELTER_YIELDS.get();
        if (list != cachedList) {
            Map<Item, Integer> map = new HashMap<>();
            for (String s : list) {
                int eq = s.indexOf('=');
                ResourceLocation id = ResourceLocation.tryParse(s.substring(0, eq).trim());
                if (id == null || !BuiltInRegistries.ITEM.containsKey(id)) continue;
                try {
                    map.put(BuiltInRegistries.ITEM.get(id), Integer.parseInt(s.substring(eq + 1).trim()));
                } catch (NumberFormatException ignored) {
                    // a broken entry is left out
                }
            }
            cachedYields = map;
            cachedList = list;
        }
        return cachedYields.getOrDefault(item, 0);
    }
}
