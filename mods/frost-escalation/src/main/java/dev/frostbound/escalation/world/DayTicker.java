package dev.frostbound.escalation.world;

import dev.frostbound.escalation.Config;
import dev.frostbound.escalation.net.SyncPayload;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetSubtitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitlesAnimationPacket;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/** Advances the world day, announces new epochs and keeps clients in sync. */
public final class DayTicker {
    private DayTicker() {}

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        MinecraftServer server = event.getServer();
        if (Config.COUNT_ONLY_WITH_PLAYERS.get() && server.getPlayerCount() == 0) return;

        WorldDays data = WorldDays.get(server);
        data.tick();

        Epoch epoch = data.epoch();
        if (epoch != data.lastAnnouncedEpoch()) {
            boolean advanced = epoch.ordinal() > data.lastAnnouncedEpoch().ordinal();
            data.setLastAnnouncedEpoch(epoch);
            if (advanced) announceEpoch(server, epoch);
            sync(server);
        } else if (server.getTickCount() % 100 == 0) {
            sync(server);
        }
    }

    @SubscribeEvent
    public static void onLogin(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            PacketDistributor.sendToPlayer(player, SyncPayload.of(WorldDays.get(player.server)));
        }
    }

    public static void sync(MinecraftServer server) {
        PacketDistributor.sendToAllPlayers(SyncPayload.of(WorldDays.get(server)));
    }

    public static void announceEpoch(MinecraftServer server, Epoch epoch) {
        Component title = epoch.title();
        Component chat = Component.translatable("message.frostescalation.epoch", title).withStyle(ChatFormatting.AQUA)
                .append(Component.literal("\n")).append(epoch.description());
        for (ServerPlayer player : server.getPlayerList().getPlayers()) {
            player.connection.send(new ClientboundSetTitlesAnimationPacket(10, 70, 20));
            player.connection.send(new ClientboundSetTitleTextPacket(title));
            player.connection.send(new ClientboundSetSubtitleTextPacket(epoch.description()));
            player.sendSystemMessage(chat);
            player.playNotifySound(SoundEvents.WITHER_SPAWN, SoundSource.HOSTILE, 0.6f, 0.6f);
        }
    }
}
