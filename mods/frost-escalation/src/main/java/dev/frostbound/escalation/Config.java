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

    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> NIGHT_INTERVAL_PER_EPOCH;
    public static final ModConfigSpec.ConfigValue<List<? extends Integer>> NIGHT_WAVES_PER_EPOCH;
    public static final ModConfigSpec.ConfigValue<List<? extends Double>> NIGHT_SIZE_PER_EPOCH;
    public static final ModConfigSpec.IntValue NIGHT_BASE_MOBS;
    public static final ModConfigSpec.DoubleValue NIGHT_MOBS_PER_DAY;
    public static final ModConfigSpec.DoubleValue NIGHT_GROUP_BONUS;
    public static final ModConfigSpec.IntValue NIGHT_MAX_MOBS_PER_WAVE;
    public static final ModConfigSpec.IntValue NIGHT_GROUP_RADIUS;
    public static final ModConfigSpec.IntValue NIGHT_MIN_DIST;
    public static final ModConfigSpec.IntValue NIGHT_MAX_DIST;
    public static final ModConfigSpec.IntValue NIGHT_FORCED_DURATION;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> NIGHT_MOBS;
    public static final ModConfigSpec.IntValue HERALD_MIN_EPOCH;
    public static final ModConfigSpec.DoubleValue HERALD_HEALTH_MULTIPLIER;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> HERALD_MOBS;
    public static final ModConfigSpec.IntValue HERALD_CORES;
    public static final ModConfigSpec.IntValue CORES_PER_PLAYER;

    public static final ModConfigSpec.IntValue RUIN_CENTER_X;
    public static final ModConfigSpec.IntValue RUIN_CENTER_Z;
    public static final ModConfigSpec.IntValue RUIN_T1_START;
    public static final ModConfigSpec.IntValue RUIN_T2_START;
    public static final ModConfigSpec.IntValue RUIN_T3_START;
    public static final ModConfigSpec.IntValue RUIN_DISCOVERY_RADIUS;
    public static final ModConfigSpec.IntValue RUIN_GUARD_RADIUS;
    public static final ModConfigSpec.IntValue RUIN_STORM_RADIUS;
    public static final ModConfigSpec.DoubleValue RUIN_ELITE_MULTIPLIER;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> RUIN_GUARD_MOBS;
    public static final ModConfigSpec.ConfigValue<String> RUIN_GUARDIAN_MOB;
    public static final ModConfigSpec.DoubleValue RUIN_GUARDIAN_HEALTH;

    public static final ModConfigSpec.ConfigValue<List<? extends String>> ELITE_KILL_COMMANDS;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> HERALD_KILL_COMMANDS;
    public static final ModConfigSpec.ConfigValue<List<? extends String>> NIGHT_SURVIVED_COMMANDS;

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

        b.comment("Frost Night sieges").push("frostNight");
        NIGHT_INTERVAL_PER_EPOCH = b.comment("Days between Frost Nights in epochs 0..4 (0 = none)")
                .defineList("intervalPerEpoch", List.of(0, 4, 3, 3, 2), () -> 0, o -> o instanceof Integer i && i >= 0);
        NIGHT_WAVES_PER_EPOCH = b.comment("Waves per night in epochs 0..4")
                .defineList("wavesPerEpoch", List.of(3, 3, 4, 4, 5), () -> 3, o -> o instanceof Integer i && i >= 1);
        NIGHT_SIZE_PER_EPOCH = b.comment("Wave size multiplier in epochs 0..4")
                .defineList("sizeMultiplierPerEpoch", List.of(1.0, 1.0, 1.0, 1.25, 1.5), () -> 1.0, o -> o instanceof Double d && d >= 0);
        NIGHT_BASE_MOBS = b.comment("Mobs per wave for a single player on day 0")
                .defineInRange("baseMobs", 4, 0, 100);
        NIGHT_MOBS_PER_DAY = b.defineInRange("mobsPerDay", 0.3, 0, 10);
        NIGHT_GROUP_BONUS = b.comment("Extra wave size per additional player in the same group (0.5 = +50%)")
                .defineInRange("groupBonus", 0.5, 0, 5);
        NIGHT_MAX_MOBS_PER_WAVE = b.defineInRange("maxMobsPerWave", 40, 1, 300);
        NIGHT_GROUP_RADIUS = b.comment("Players this close to each other are besieged as one group")
                .defineInRange("groupRadius", 48, 8, 512);
        NIGHT_MIN_DIST = b.defineInRange("spawnMinDistance", 24, 4, 128);
        NIGHT_MAX_DIST = b.defineInRange("spawnMaxDistance", 40, 8, 128);
        NIGHT_FORCED_DURATION = b.comment("Length in ticks of a night started by command during the day")
                .defineInRange("forcedDurationTicks", 6000, 600, 24000);
        NIGHT_MOBS = b.comment("Siege mob pool; repeat an id to make it more common, unknown ids are skipped")
                .defineList("mobs", List.of("minecraft:zombie", "minecraft:zombie", "minecraft:zombie", "minecraft:skeleton",
                        "minecraft:skeleton", "minecraft:stray", "minecraft:stray", "minecraft:spider", "minecraft:creeper",
                        "minecraft:husk", "minecraft:witch"), () -> "minecraft:zombie", o -> o instanceof String);
        HERALD_MIN_EPOCH = b.comment("First epoch in which a Frost Herald leads the last wave")
                .defineInRange("heraldMinEpoch", 3, 0, 5);
        HERALD_HEALTH_MULTIPLIER = b.defineInRange("heraldHealthMultiplier", 3.0, 1, 50);
        HERALD_MOBS = b.defineList("heraldMobs", List.of("minecraft:zombie", "minecraft:skeleton", "minecraft:stray", "minecraft:vindicator"),
                () -> "minecraft:zombie", o -> o instanceof String);
        HERALD_CORES = b.comment("Frost Cores dropped by a Frost Herald")
                .defineInRange("heraldCores", 2, 0, 64);
        CORES_PER_PLAYER = b.comment("Frost Cores given to every participant who survives the night")
                .defineInRange("coresPerPlayer", 1, 0, 64);
        b.pop();

        b.comment("Old-world ruins. Density, kinds and weights live in the datapack (worldgen/structure_set/ruins.json),",
                "loot in loot_table/ruins. Ruins only appear in newly generated chunks.").push("ruins");
        RUIN_CENTER_X = b.comment("World centre the distance tiers are measured from")
                .defineInRange("centerX", 0, -30000000, 30000000);
        RUIN_CENTER_Z = b.defineInRange("centerZ", 0, -30000000, 30000000);
        RUIN_T1_START = b.comment("No ruins closer than this to the centre; tier 1 (fresh ruins) starts here")
                .defineInRange("tier1Start", 150, 0, 100000);
        RUIN_T2_START = b.comment("Tier 2 (abandoned) from this distance").defineInRange("tier2Start", 700, 0, 100000);
        RUIN_T3_START = b.comment("Tier 3 (permafrost) from this distance").defineInRange("tier3Start", 2200, 0, 100000);
        RUIN_DISCOVERY_RADIUS = b.comment("A ruin counts as found when a player comes this close")
                .defineInRange("discoveryRadius", 24, 4, 128);
        RUIN_GUARD_RADIUS = b.comment("The first player this close wakes the ruin's guard, once per ruin (0 = no guards)")
                .defineInRange("guardRadius", 24, 0, 128);
        RUIN_STORM_RADIUS = b.comment("Eye of the storm: a blizzard that never ends this close to tier 3 ruins (0 = off)")
                .defineInRange("stormRadius", 48, 0, 256);
        RUIN_ELITE_MULTIPLIER = b.comment("Elite chance multiplier for mobs spawning inside ruins; in tier 3 elites also get one extra trait")
                .defineInRange("eliteMultiplier", 2.0, 1, 10);
        RUIN_GUARD_MOBS = b.comment("Guard mob pool")
                .defineList("guardMobs", List.of("minecraft:stray", "minecraft:zombie", "minecraft:skeleton"),
                        () -> "minecraft:stray", o -> o instanceof String);
        RUIN_GUARDIAN_MOB = b.comment("Ruin Guardian that leads the guard of tier 3 ruins: three traits, extra health, drops a thermal element")
                .define("guardianMob", "minecraft:vindicator");
        RUIN_GUARDIAN_HEALTH = b.defineInRange("guardianHealthMultiplier", 2.0, 1, 20);
        b.pop();

        b.comment("Commands run as the server for rewards; {player} is replaced with the player name.",
                "Used to feed the Pufferfish's Skills tree \"Frost soul\" (puffish_skills:frost). Failing commands are ignored.").push("rewardCommands");
        ELITE_KILL_COMMANDS = b.defineListAllowEmpty("eliteKill",
                List.of("puffish_skills experience add {player} puffish_skills:frost 25"), () -> "", o -> o instanceof String);
        HERALD_KILL_COMMANDS = b.defineListAllowEmpty("heraldKill",
                List.of("puffish_skills experience add {player} puffish_skills:frost 150"), () -> "", o -> o instanceof String);
        NIGHT_SURVIVED_COMMANDS = b.defineListAllowEmpty("nightSurvived",
                List.of("puffish_skills experience add {player} puffish_skills:frost 100"), () -> "", o -> o instanceof String);
        b.pop();

        SPEC = b.build();
    }

    private Config() {}
}
