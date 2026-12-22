package dev.frostbound.escalation.siege;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

import dev.frostbound.escalation.Config;
import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.RewardCommands;
import dev.frostbound.escalation.item.ModItems;
import dev.frostbound.escalation.mob.MobScaling;
import dev.frostbound.escalation.weather.Blizzard;
import dev.frostbound.escalation.world.DayTicker;
import dev.frostbound.escalation.world.Epoch;
import dev.frostbound.escalation.world.WorldDays;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetSubtitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitlesAnimationPacket;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.BossEvent;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;
import net.neoforged.neoforge.event.entity.player.CanPlayerSleepEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Frost Night: a siege on scheduled nights. Waves spawn in a ring around each group of players,
 * a Frost Herald leads the last wave in late epochs, survivors get Frost Cores at dawn.
 */
public final class FrostNight {
    private static final String HERALD_TAG = "frostescalation:herald";
    private static final ResourceLocation SIEGE_FOLLOW = FrostEscalation.id("siege_follow");
    private static final ResourceLocation HERALD_HEALTH = FrostEscalation.id("herald_health");

    private static ServerBossEvent nightBar;
    private static final Map<UUID, ServerBossEvent> heraldBars = new HashMap<>();
    /** Players who were in the overworld while waves spawned; they get the dawn reward. */
    private static final Set<UUID> participants = new HashSet<>();

    private FrostNight() {}

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        MinecraftServer server = event.getServer();
        if (server.getPlayerCount() == 0) return;
        WorldDays data = WorldDays.get(server);
        ServerLevel overworld = server.overworld();

        if (!data.nightActive()) {
            int interval = interval(data.epoch());
            if (interval <= 0) return;
            long day = data.day();
            if (data.nextNightDay() < 0) {
                data.setNextNightDay(day + interval);
                DayTicker.sync(server);
                return;
            }
            if (day < data.nextNightDay()) return;
            if (data.warnedNightDay() != data.nextNightDay()) {
                data.setWarnedNightDay(data.nextNightDay());
                broadcast(server, Component.translatable("message.frostescalation.night_warning").withStyle(ChatFormatting.RED));
                DayTicker.sync(server);
            }
            long time = overworld.getDayTime() % 24000;
            if (time >= 12500 && time < 18000) start(server);
            return;
        }

        long now = overworld.getGameTime();
        long duration = Math.max(data.nightEndTick() - data.nightStartTick(), 1);
        int total = data.nightWavesTotal();
        if (data.nightWavesSpawned() < total && now >= data.nightStartTick() + data.nightWavesSpawned() * duration / total) {
            spawnWave(server, data, data.nightWavesSpawned() == total - 1);
            data.countWave();
        }
        if (server.getTickCount() % 10 == 0) updateBars(server, data, now);
        if (now >= data.nightEndTick()) finish(server, true);
    }

    /** Starts a night now. During the day it lasts the configured forced duration, at night until dawn. */
    public static void start(MinecraftServer server) {
        WorldDays data = WorldDays.get(server);
        if (data.nightActive()) return;
        ServerLevel overworld = server.overworld();
        long time = overworld.getDayTime() % 24000;
        long duration = time >= 12000 && time < 23000 ? 23500 - time : Config.NIGHT_FORCED_DURATION.get();
        duration = Math.max(duration, 2400);
        long now = overworld.getGameTime();
        data.beginNight(now, now + duration, waves(data.epoch()));
        participants.clear();
        overworld.setWeatherParameters(0, (int) duration, true, false);

        nightBar = new ServerBossEvent(Component.empty(), BossEvent.BossBarColor.BLUE, BossEvent.BossBarOverlay.NOTCHED_10);
        nightBar.setDarkenScreen(true);
        nightBar.setCreateWorldFog(true);
        for (ServerPlayer player : server.getPlayerList().getPlayers()) {
            nightBar.addPlayer(player);
            title(player, Component.translatable("title.frostescalation.night_start").withStyle(ChatFormatting.AQUA, ChatFormatting.BOLD),
                    Component.translatable("subtitle.frostescalation.night_start").withStyle(ChatFormatting.GRAY));
            player.playNotifySound(SoundEvents.WITHER_SPAWN, SoundSource.HOSTILE, 0.8f, 0.5f);
        }
        updateBars(server, data, now);
        DayTicker.sync(server);
    }

    /** Ends the night. Survivors are rewarded only on a natural dawn. */
    public static void finish(MinecraftServer server, boolean victory) {
        WorldDays data = WorldDays.get(server);
        if (!data.nightActive()) return;
        data.endNight();
        int interval = interval(data.epoch());
        data.setNextNightDay(interval > 0 ? data.day() + interval : -1);

        if (victory) {
            int cores = Config.CORES_PER_PLAYER.get();
            for (ServerPlayer player : server.getPlayerList().getPlayers()) {
                if (participants.contains(player.getUUID()) && player.isAlive()) {
                    if (cores > 0) {
                        ItemStack stack = new ItemStack(ModItems.FROST_CORE.get(), cores);
                        if (!player.getInventory().add(stack)) player.drop(stack, false);
                    }
                    RewardCommands.run(player, Config.NIGHT_SURVIVED_COMMANDS.get());
                }
                title(player, Component.translatable("title.frostescalation.night_survived").withStyle(ChatFormatting.GOLD, ChatFormatting.BOLD),
                        participants.contains(player.getUUID())
                                ? Component.translatable("subtitle.frostescalation.night_reward", cores).withStyle(ChatFormatting.AQUA)
                                : Component.empty());
                player.playNotifySound(SoundEvents.UI_TOAST_CHALLENGE_COMPLETE, SoundSource.MASTER, 1f, 1f);
            }
        } else {
            broadcast(server, Component.translatable("message.frostescalation.night_stopped").withStyle(ChatFormatting.GRAY));
        }
        clearBars();
        participants.clear();
        DayTicker.sync(server);
    }

    private static void spawnWave(MinecraftServer server, WorldDays data, boolean lastWave) {
        ServerLevel level = server.overworld();
        Epoch epoch = data.epoch();
        boolean herald = lastWave && epoch.ordinal() >= Config.HERALD_MIN_EPOCH.get();
        for (List<ServerPlayer> group : groups(level)) {
            group.forEach(p -> participants.add(p.getUUID()));
            int count = waveSize(data.day(), epoch, group.size());
            ServerPlayer anchor = group.get(0);
            int spawned = 0;
            for (int attempt = 0; attempt < count * 4 && spawned < count; attempt++) {
                if (spawnSiegeMob(level, anchor, group, pick(Config.NIGHT_MOBS.get(), level.random)) != null) spawned++;
            }
            if (herald) spawnHerald(level, anchor, group);
        }
        Component msg = Component.translatable("message.frostescalation.wave", data.nightWavesSpawned() + 1, data.nightWavesTotal())
                .withStyle(ChatFormatting.AQUA);
        for (ServerPlayer player : level.players()) {
            player.displayClientMessage(msg, true);
            player.playNotifySound(SoundEvents.RAID_HORN.value(), SoundSource.HOSTILE, 1.5f, 1f);
        }
    }

    private static Mob spawnSiegeMob(ServerLevel level, ServerPlayer anchor, List<ServerPlayer> group, EntityType<?> type) {
        if (type == null) return null;
        BlockPos pos = Blizzard.surfaceSpot(level, anchor.blockPosition(), level.random, Config.NIGHT_MIN_DIST.get(), Config.NIGHT_MAX_DIST.get());
        if (pos == null) return null;
        Entity entity = type.create(level, null, pos, MobSpawnType.EVENT, false, false);
        if (!(entity instanceof Mob mob)) {
            if (entity != null) entity.discard();
            return null;
        }
        AttributeInstance follow = mob.getAttribute(Attributes.FOLLOW_RANGE);
        if (follow != null && !follow.hasModifier(SIEGE_FOLLOW)) {
            follow.addPermanentModifier(new AttributeModifier(SIEGE_FOLLOW, 48, AttributeModifier.Operation.ADD_VALUE));
        }
        level.addFreshEntityWithPassengers(mob);
        mob.setTarget(nearest(group, mob));
        return mob;
    }

    private static void spawnHerald(ServerLevel level, ServerPlayer anchor, List<ServerPlayer> group) {
        for (int attempt = 0; attempt < 10; attempt++) {
            EntityType<?> type = pick(Config.HERALD_MOBS.get(), level.random);
            if (type == null) return;
            BlockPos pos = Blizzard.surfaceSpot(level, anchor.blockPosition(), level.random, Config.NIGHT_MIN_DIST.get(), Config.NIGHT_MAX_DIST.get());
            if (pos == null) continue;
            Entity entity = type.create(level, e -> e.getPersistentData().putBoolean(MobScaling.NO_ELITE_TAG, true),
                    pos, MobSpawnType.EVENT, false, false);
            if (!(entity instanceof Mob mob)) {
                if (entity != null) entity.discard();
                return;
            }
            level.addFreshEntityWithPassengers(mob);
            MobScaling.makeElite(mob, MobScaling.rollTraits(mob.getRandom(), 3));
            AttributeInstance health = mob.getAttribute(Attributes.MAX_HEALTH);
            if (health != null && !health.hasModifier(HERALD_HEALTH)) {
                health.addPermanentModifier(new AttributeModifier(HERALD_HEALTH, Config.HERALD_HEALTH_MULTIPLIER.get() - 1,
                        AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
            }
            AttributeInstance follow = mob.getAttribute(Attributes.FOLLOW_RANGE);
            if (follow != null && !follow.hasModifier(SIEGE_FOLLOW)) {
                follow.addPermanentModifier(new AttributeModifier(SIEGE_FOLLOW, 48, AttributeModifier.Operation.ADD_VALUE));
            }
            mob.setHealth(mob.getMaxHealth());
            mob.getPersistentData().putBoolean(HERALD_TAG, true);
            mob.setCustomName(Component.translatable("entity.frostescalation.herald").withStyle(ChatFormatting.DARK_AQUA, ChatFormatting.BOLD));
            mob.addEffect(new MobEffectInstance(MobEffects.GLOWING, MobEffectInstance.INFINITE_DURATION, 0, false, false));
            mob.setTarget(nearest(group, mob));

            ServerBossEvent bar = new ServerBossEvent(mob.getDisplayName(), BossEvent.BossBarColor.PURPLE, BossEvent.BossBarOverlay.PROGRESS);
            group.forEach(bar::addPlayer);
            heraldBars.put(mob.getUUID(), bar);
            for (ServerPlayer player : group) {
                player.sendSystemMessage(Component.translatable("message.frostescalation.herald").withStyle(ChatFormatting.DARK_AQUA));
            }
            return;
        }
    }

    private static void updateBars(MinecraftServer server, WorldDays data, long now) {
        if (nightBar == null) {
            // Server restarted mid-night: recreate the bar.
            nightBar = new ServerBossEvent(Component.empty(), BossEvent.BossBarColor.BLUE, BossEvent.BossBarOverlay.NOTCHED_10);
            nightBar.setDarkenScreen(true);
        }
        long duration = Math.max(data.nightEndTick() - data.nightStartTick(), 1);
        nightBar.setProgress(Math.max(0f, Math.min(1f, (data.nightEndTick() - now) / (float) duration)));
        nightBar.setName(Component.translatable("bossbar.frostescalation.night",
                Math.max(data.nightWavesSpawned(), 1), data.nightWavesTotal()).withStyle(ChatFormatting.AQUA));
        for (ServerPlayer player : server.getPlayerList().getPlayers()) {
            if (!nightBar.getPlayers().contains(player)) nightBar.addPlayer(player);
        }

        ServerLevel level = server.overworld();
        Iterator<Map.Entry<UUID, ServerBossEvent>> it = heraldBars.entrySet().iterator();
        while (it.hasNext()) {
            Map.Entry<UUID, ServerBossEvent> e = it.next();
            Entity entity = level.getEntity(e.getKey());
            if (!(entity instanceof LivingEntity living) || !living.isAlive()) {
                e.getValue().removeAllPlayers();
                it.remove();
            } else {
                e.getValue().setProgress(living.getHealth() / living.getMaxHealth());
            }
        }
    }

    private static void clearBars() {
        if (nightBar != null) nightBar.removeAllPlayers();
        nightBar = null;
        heraldBars.values().forEach(ServerBossEvent::removeAllPlayers);
        heraldBars.clear();
    }

    @SubscribeEvent
    public static void onSleep(CanPlayerSleepEvent event) {
        if (event.getEntity().level() instanceof ServerLevel level && WorldDays.get(level.getServer()).nightActive()) {
            event.setProblem(Player.BedSleepingProblem.OTHER_PROBLEM);
            event.getEntity().displayClientMessage(Component.translatable("message.frostescalation.no_sleep").withStyle(ChatFormatting.RED), true);
        }
    }

    @SubscribeEvent
    public static void onHeraldDeath(LivingDeathEvent event) {
        if (event.getEntity().getPersistentData().getBoolean(HERALD_TAG)
                && event.getSource().getEntity() instanceof ServerPlayer killer) {
            RewardCommands.run(killer, Config.HERALD_KILL_COMMANDS.get());
        }
    }

    @SubscribeEvent
    public static void onDrops(LivingDropsEvent event) {
        LivingEntity entity = event.getEntity();
        if (!entity.getPersistentData().getBoolean(HERALD_TAG)) return;
        int cores = Config.HERALD_CORES.get();
        if (cores > 0) {
            event.getDrops().add(new ItemEntity(entity.level(), entity.getX(), entity.getY(), entity.getZ(),
                    new ItemStack(ModItems.FROST_CORE.get(), cores)));
        }
    }

    @SubscribeEvent
    public static void onServerStopped(ServerStoppedEvent event) {
        clearBars();
        participants.clear();
    }

    /** Clusters overworld players: anyone within groupRadius of a group's first player joins it. */
    private static List<List<ServerPlayer>> groups(ServerLevel level) {
        double radiusSq = Math.pow(Config.NIGHT_GROUP_RADIUS.get(), 2);
        List<List<ServerPlayer>> groups = new ArrayList<>();
        for (ServerPlayer player : level.players()) {
            if (player.isSpectator() || !player.isAlive()) continue;
            List<ServerPlayer> home = null;
            for (List<ServerPlayer> g : groups) {
                if (g.get(0).distanceToSqr(player) <= radiusSq) {
                    home = g;
                    break;
                }
            }
            if (home == null) groups.add(home = new ArrayList<>());
            home.add(player);
        }
        return groups;
    }

    private static Player nearest(List<ServerPlayer> group, Mob mob) {
        Player best = null;
        double bestDist = Double.MAX_VALUE;
        for (ServerPlayer p : group) {
            double d = p.distanceToSqr(mob);
            if (d < bestDist) {
                bestDist = d;
                best = p;
            }
        }
        return best;
    }

    private static EntityType<?> pick(List<? extends String> ids, RandomSource random) {
        if (ids.isEmpty()) return null;
        return EntityType.byString(ids.get(random.nextInt(ids.size()))).orElse(null);
    }

    public static int waveSize(long day, Epoch epoch, int players) {
        double base = Config.NIGHT_BASE_MOBS.get() + day * Config.NIGHT_MOBS_PER_DAY.get();
        double group = 1 + Config.NIGHT_GROUP_BONUS.get() * (players - 1);
        double size = base * group * byEpoch(Config.NIGHT_SIZE_PER_EPOCH.get(), epoch, 1.0);
        return (int) Math.min(Math.round(size), Config.NIGHT_MAX_MOBS_PER_WAVE.get());
    }

    public static int interval(Epoch epoch) {
        return byEpoch(Config.NIGHT_INTERVAL_PER_EPOCH.get(), epoch, 0);
    }

    private static int waves(Epoch epoch) {
        return Math.max(1, byEpoch(Config.NIGHT_WAVES_PER_EPOCH.get(), epoch, 3));
    }

    private static <T> T byEpoch(List<? extends T> list, Epoch epoch, T fallback) {
        if (list.isEmpty()) return fallback;
        return list.get(Math.min(epoch.ordinal(), list.size() - 1));
    }

    private static void title(ServerPlayer player, Component title, Component subtitle) {
        player.connection.send(new ClientboundSetTitlesAnimationPacket(10, 60, 20));
        player.connection.send(new ClientboundSetTitleTextPacket(title));
        player.connection.send(new ClientboundSetSubtitleTextPacket(subtitle));
    }

    private static void broadcast(MinecraftServer server, Component message) {
        for (ServerPlayer player : server.getPlayerList().getPlayers()) player.sendSystemMessage(message);
    }
}
