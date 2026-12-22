package dev.frostbound.escalation.net;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.world.WorldDays;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/** Server → client: current day, epoch and blizzard state for the HUD and fog. */
public record SyncPayload(long day, int epoch, float dayProgress, boolean blizzard) implements CustomPacketPayload {
    public static final Type<SyncPayload> TYPE = new Type<>(FrostEscalation.id("sync"));
    public static final StreamCodec<FriendlyByteBuf, SyncPayload> CODEC = StreamCodec.composite(
            ByteBufCodecs.VAR_LONG, SyncPayload::day,
            ByteBufCodecs.VAR_INT, SyncPayload::epoch,
            ByteBufCodecs.FLOAT, SyncPayload::dayProgress,
            ByteBufCodecs.BOOL, SyncPayload::blizzard,
            SyncPayload::new);

    public static SyncPayload of(WorldDays data) {
        return new SyncPayload(data.day(), data.epoch().ordinal(), data.dayProgress(), data.blizzardActive());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
