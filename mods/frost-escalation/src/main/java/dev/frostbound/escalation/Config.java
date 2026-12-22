package dev.frostbound.escalation;

import java.util.List;

import net.neoforged.neoforge.common.ModConfigSpec;

/** Server config: config/frostescalation-server.toml. Everything balance-related lives here. */
public final class Config {
    public static final ModConfigSpec SPEC;

    public static final ModConfigSpec.IntValue TICKS_PER_DAY;
    public static final ModConfigSpec.BooleanValue COUNT_ONLY_WITH_PLAYERS;
    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> EPOCH_START_DAYS;

    public static final ModConfigSpec.DoubleValue HEALTH_PER_DAY;
    public static final ModConfigSpec.DoubleValue HEALTH_CAP;
    public static final ModConfigSpec.DoubleValue DAMAGE_PER_DAY;
    public static final ModConfigSpec.DoubleValue DAMAGE_CAP;
    public static final ModConfigSpec.DoubleValue ARMOR_PER_DAY;
    public static final ModConfigSpec.DoubleValue ARMOR_CAP;
    public static final ModConfigSpec.DoubleValue SPEED_PER_DAY;
    public static final ModConfigSpec.DoubleValue SPEED_CAP;
    public static final ModConfigSpec.DoubleValue FOLLOW_PER_DAY;
    public static final ModConfigSpec.DoubleValue FOLLOW_CAP;
    public static final ModConfigSpec.DoubleValue KNOCKBACK_PER_DAY;
    public static final ModConfigSpec.DoubleValue KNOCKBACK_CAP;
    public static final ModConfigSpec.DoubleValue BOSS_FACTOR;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> EXTRA_BOSSES;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> SCALING_BLACKLIST;

    public static final ModConfigSpec.IntValue ELITE_START_DAY;
    public static final ModConfigSpec.DoubleValue ELITE_START_CHANCE;
    public static final ModConfigSpec.IntValue ELITE_MAX_DAY;
    public static final ModConfigSpec.DoubleValue ELITE_MAX_CHANCE;
    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> ELITE_TRAITS_PER_EPOCH;
    public static final ModConfigSpec.IntValue ELITE_XP_MULTIPLIER;
    public static final ModConfigSpec.DoubleValue ELITE_SHARD_CHANCE;
    public static final ModConfigSpec.IntValue ICY_FREEZE_TICKS;

    public static final ModConfigSpec.IntValue BLIZZARD_MIN_EPOCH;
    public static final ModConfigSpec.DoubleValue BLIZZARD_CHANCE_PER_DAY;
    public static final ModConfigSpec.IntValue BLIZZARD_MIN_SECONDS;
    public static final ModConfigSpec.IntValue BLIZZARD_MAX_SECONDS;
    public static final ModConfigSpec.IntValue BLIZZARD_FROST_CAP;
    public static final ModConfigSpec.IntValue BLIZZARD_SPAWN_INTERVAL;
    public static final ModConfigSpec.IntValue BLIZZARD_SPAWN_COUNT;
    public static final ModConfigSpec.IntValue BLIZZARD_MOB_LIMIT;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> BLIZZARD_MOBS;

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();

        b.comment("World day counter").push("days");
        TICKS_PER_DAY = b.comment("Length of one Frost Escalation day in ticks (24000 = 20 real minutes)")
                .defineInRange("ticksPerDay", 24000, 1200, 240000);
        COUNT_ONLY_WITH_PLAYERS = b.comment("Days only advance while at least one player is online")
                .define("countOnlyWithPlayers", true);
        EPOCH_START_DAYS = b.comment("First day of epochs 1..4 (epoch 0 starts at day 0)")
                .defineList("epochStartDays", List.of(5, 12, 24, 40), () -> 0, o -> o instanceof Integer i && i >= 0);
        b.pop();

        b.comment("Per-day mob attribute growth. perDay is a fraction (0.05 = +5% per day), cap is the maximum bonus").push("scaling");
        HEALTH_PER_DAY = b.defineInRange("healthPerDay", 0.05, 0, 10);
        HEALTH_CAP = b.defineInRange("healthCap", 4.0, 0, 100);
        DAMAGE_PER_DAY = b.defineInRange("damagePerDay", 0.03, 0, 10);
        DAMAGE_CAP = b.defineInRange("damageCap", 2.5, 0, 100);
        ARMOR_PER_DAY = b.comment("Flat armor points per day").defineInRange("armorPerDay", 0.25, 0, 10);
        ARMOR_CAP = b.defineInRange("armorCap", 20.0, 0, 100);
        SPEED_PER_DAY = b.defineInRange("speedPerDay", 0.005, 0, 1);
        SPEED_CAP = b.defineInRange("speedCap", 0.25, 0, 5);
        FOLLOW_PER_DAY = b.defineInRange("followRangePerDay", 0.01, 0, 1);
        FOLLOW_CAP = b.defineInRange("followRangeCap", 1.0, 0, 5);
        KNOCKBACK_PER_DAY = b.comment("Flat knockback resistance per day (1.0 = immune)").defineInRange("knockbackPerDay", 0.01, 0, 1);
        KNOCKBACK_CAP = b.defineInRange("knockbackCap", 0.6, 0, 1);
        BOSS_FACTOR = b.comment("Bosses (#c:bosses and extraBosses) get this fraction of the normal bonus")
                .defineInRange("bossFactor", 0.3, 0, 1);
        EXTRA_BOSSES = b.comment("Extra entity ids treated as bosses")
                .defineListAllowEmpty("extraBosses", List.of(), () -> "", o -> o instanceof String);
        SCALING_BLACKLIST = b.comment("Entity ids that are never scaled or made elite")
                .defineListAllowEmpty("blacklist", List.of(), () -> "", o -> o instanceof String);
        b.pop();

        b.comment("Elite mobs").push("elites");
        ELITE_START_DAY = b.defineInRange("startDay", 5, 0, 10000);
        ELITE_START_CHANCE = b.defineInRange("startChance", 0.03, 0, 1);
        ELITE_MAX_DAY = b.defineInRange("maxChanceDay", 40, 0, 10000);
        ELITE_MAX_CHANCE = b.defineInRange("maxChance", 0.35, 0, 1);
        ELITE_TRAITS_PER_EPOCH = b.comment("Max traits an elite can roll in epochs 0..4")
                .defineList("maxTraitsPerEpoch", List.of(0, 1, 2, 3, 3), () -> 0, o -> o instanceof Integer i && i >= 0);
        ELITE_XP_MULTIPLIER = b.defineInRange("xpMultiplier", 3, 1, 100);
        ELITE_SHARD_CHANCE = b.comment("Chance for an elite to drop a Frost Shard")
                .defineInRange("shardChance", 0.25, 0, 1);
        ICY_FREEZE_TICKS = b.comment("Freeze ticks added by an Icy hit (140 = fully frozen)")
                .defineInRange("icyFreezeTicks", 120, 0, 1000);
        b.pop();

        b.comment("Daytime blizzards").push("blizzard");
        BLIZZARD_MIN_EPOCH = b.comment("First epoch (0..4) in which blizzards start on their own")
                .defineInRange("minEpoch", 2, 0, 4);
        BLIZZARD_CHANCE_PER_DAY = b.comment("Expected number of blizzards per day once allowed")
                .defineInRange("chancePerDay", 0.5, 0, 10);
        BLIZZARD_MIN_SECONDS = b.defineInRange("minDurationSeconds", 150, 10, 3600);
        BLIZZARD_MAX_SECONDS = b.defineInRange("maxDurationSeconds", 360, 10, 3600);
        BLIZZARD_FROST_CAP = b.comment("Frost overlay on players outdoors, in freeze ticks (140+ deals freeze damage)")
                .defineInRange("frostCap", 100, 0, 300);
        BLIZZARD_SPAWN_INTERVAL = b.comment("Ticks between extra mob spawns around each outdoor player")
                .defineInRange("spawnIntervalTicks", 200, 20, 12000);
        BLIZZARD_SPAWN_COUNT = b.defineInRange("spawnCount", 2, 0, 20);
        BLIZZARD_MOB_LIMIT = b.comment("No extra spawns if this many monsters are already within 48 blocks")
                .defineInRange("nearbyMobLimit", 20, 0, 200);
        BLIZZARD_MOBS = b.defineList("mobs", List.of("minecraft:stray", "minecraft:stray", "minecraft:zombie", "minecraft:skeleton"),
                () -> "minecraft:stray", o -> o instanceof String);
        b.pop();

        SPEC = b.build();
    }

    private Config() {}
}
