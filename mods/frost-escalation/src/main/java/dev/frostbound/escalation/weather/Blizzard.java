package dev.frostbound.escalation.weather;

import java.util.List;

import dev.frostbound.escalation.Config;
import dev.frostbound.escalation.ruin.Ruins;
import dev.frostbound.escalation.skill.SkillAbilities;
import dev.frostbound.escalation.sound.ModSounds;
import dev.frostbound.escalation.world.DayTicker;
import dev.frostbound.escalation.world.WorldDays;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.Heightmap;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** Daytime blizzards: heavy snow, frost on exposed players, extra mobs. Visuals and sound live in client.BlizzardFx. */
public final class Blizzard {
    private Blizzard() {}

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        MinecraftServer server = event.getServer();
        if (server.getPlayerCount() == 0) return;
        WorldDays data = WorldDays.get(server);
        ServerLevel overworld = server.overworld();

        boolean global = data.blizzardActive();
        if (!global) {
            // the next blizzard is rolled ahead (same odds as a chance per daytime tick), so it can be forecast
            long now = overworld.getGameTime();
            if (data.nextBlizzardAt() < 0) {
                schedule(data, overworld);
            } else if (now >= data.nextBlizzardAt()) {
                if (data.epoch().ordinal() < Config.BLIZZARD_MIN_EPOCH.get()) schedule(data, overworld);
                else if (overworld.isDay()) start(server, data.nextBlizzardLength());
                else data.scheduleBlizzard(now + ticksToMorning(overworld), data.nextBlizzardLength());
            }
        } else {
            int left = data.blizzardTicks() - 1;
            data.setBlizzardTicks(left);
            if (left == 0) {
                end(server);
                global = false;
            }
        }
        // Players in the eye of the storm around a tier 3 ruin get the blizzard even when the sky is clear elsewhere.
        if (!global && !Ruins.anyInStorm()) return;

        int interval = Config.BLIZZARD_SPAWN_INTERVAL.get();
        for (ServerPlayer player : overworld.players()) {
            if (!global && !Ruins.inStorm(player)) continue;
            if (player.isCreative() || player.isSpectator() || !isOutdoors(player)) continue;
            if (!SkillAbilities.has(player, SkillAbilities.THICK_BLOOD)) frost(player);
            if ((server.getTickCount() + player.getId()) % interval == 0) spawnAround(overworld, player);
        }
    }

    public static void start(MinecraftServer server, int ticks) {
        WorldDays data = WorldDays.get(server);
        boolean wasActive = data.blizzardActive();
        data.setBlizzardTicks(ticks);
        server.overworld().setWeatherParameters(0, ticks, true, false);
        if (!wasActive) {
            for (ServerPlayer player : server.getPlayerList().getPlayers()) {
                player.sendSystemMessage(Component.translatable("message.frostescalation.blizzard_start").withStyle(ChatFormatting.AQUA));
                player.playNotifySound(ModSounds.BLIZZARD_GUST.get(), SoundSource.WEATHER, 1f, 0.8f);
            }
        }
        DayTicker.sync(server);
    }

    public static void stop(MinecraftServer server) {
        WorldDays.get(server).setBlizzardTicks(0);
        end(server);
    }

    private static void end(MinecraftServer server) {
        server.overworld().setWeatherParameters(6000, 0, false, false);
        schedule(WorldDays.get(server), server.overworld());
        for (ServerPlayer player : server.getPlayerList().getPlayers()) {
            player.sendSystemMessage(Component.translatable("message.frostescalation.blizzard_end").withStyle(ChatFormatting.GRAY));
        }
        DayTicker.sync(server);
    }

    /**
     * Rolls the next blizzard: the wait counts daytime only (a daytime tick has the chance BLIZZARD_CHANCE_PER_DAY /
     * TICKS_PER_DAY, as when it was rolled tick by tick), so it always starts by day. Also its length.
     */
    public static void schedule(WorldDays data, ServerLevel overworld) {
        RandomSource random = overworld.random;
        double mean = Config.TICKS_PER_DAY.get() / Math.max(0.01, Config.BLIZZARD_CHANCE_PER_DAY.get());
        double wait = -Math.log(1 - random.nextDouble()) * mean;
        long t = overworld.getGameTime();
        long dayTime = overworld.getDayTime() % 24000;
        while (wait > 0) {
            if (dayTime < 12000) {
                long step = Math.min((long) Math.ceil(wait), 12000 - dayTime);
                t += step;
                dayTime += step;
                wait -= step;
            } else {
                t += 24000 - dayTime;
                dayTime = 0;
            }
        }
        data.scheduleBlizzard(t, randomDuration(random));
    }

    private static long ticksToMorning(ServerLevel overworld) {
        long dayTime = overworld.getDayTime() % 24000;
        return 24000 - dayTime + 200;
    }

    public static int randomDuration(RandomSource random) {
        int min = Config.BLIZZARD_MIN_SECONDS.get();
        int max = Math.max(Config.BLIZZARD_MAX_SECONDS.get(), min);
        return Mth.nextInt(random, min, max) * 20;
    }

    private static boolean isOutdoors(ServerPlayer player) {
        return player.level().canSeeSky(BlockPos.containing(player.getEyePosition()));
    }

    /** Builds up a frost overlay (and the vanilla frozen slowdown) while staying below freeze damage. */
    private static void frost(ServerPlayer player) {
        int cap = Config.BLIZZARD_FROST_CAP.get();
        if (!player.canFreeze() || player.getTicksFrozen() >= cap) return;
        // Vanilla thaws 2 ticks per tick outside powder snow, so +3 nets +1 per tick.
        player.setTicksFrozen(Math.min(player.getTicksFrozen() + 3, cap));
    }

    private static void spawnAround(ServerLevel level, ServerPlayer player) {
        if (level.getEntitiesOfClass(Monster.class, player.getBoundingBox().inflate(48)).size() >= Config.BLIZZARD_MOB_LIMIT.get()) return;
        List<? extends String> mobs = Config.BLIZZARD_MOBS.get();
        if (mobs.isEmpty()) return;
        RandomSource random = level.random;
        for (int i = 0; i < Config.BLIZZARD_SPAWN_COUNT.get(); i++) {
            EntityType<?> type = EntityType.byString(mobs.get(random.nextInt(mobs.size()))).orElse(null);
            if (type == null) continue;
            BlockPos pos = surfaceSpot(level, player.blockPosition(), random, 18, 32);
            if (pos == null) continue;
            var entity = type.create(level, null, pos, MobSpawnType.EVENT, false, false);
            if (entity == null) continue;
            if (entity instanceof Mob mob) mob.setTarget(player);
            level.addFreshEntityWithPassengers(entity);
        }
    }

    /** Random surface position in a ring around the centre, or null if that spot is unsuitable. */
    public static BlockPos surfaceSpot(ServerLevel level, BlockPos centre, RandomSource random, int minDist, int maxDist) {
        double angle = random.nextDouble() * Math.PI * 2;
        double dist = minDist + random.nextDouble() * (maxDist - minDist);
        int x = centre.getX() + (int) Math.round(Math.cos(angle) * dist);
        int z = centre.getZ() + (int) Math.round(Math.sin(angle) * dist);
        if (!level.hasChunkAt(new BlockPos(x, 0, z))) return null;
        int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z);
        BlockPos pos = new BlockPos(x, y, z);
        if (!level.getBlockState(pos.below()).isFaceSturdy(level, pos.below(), Direction.UP)
                && !level.getBlockState(pos.below()).is(Blocks.SNOW)) return null;
        if (!level.getFluidState(pos.below()).isEmpty()) return null;
        return pos;
    }
}
