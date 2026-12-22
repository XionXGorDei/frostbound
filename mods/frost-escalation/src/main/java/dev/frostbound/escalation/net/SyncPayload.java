package dev.frostbound.escalation.net;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.world.WorldDays;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/** Server → client: day, epoch, blizzard and Frost Night state for the HUD and fog. nightInDays is -1 when none is scheduled. */
public record SyncPayload(long day, int epoch, float dayProgress, boolean blizzard, int nightInDays, boolean nightActive) implements CustomPacketPayload {
    public static final Type<SyncPayload> TYPE = new Type<>(FrostEscalation.id("sync"));
    public static final StreamCodec<FriendlyByteBuf, SyncPayload> CODEC = StreamCodec.composite(
            ByteBufCodecs.VAR_LONG, SyncPayload::day,
            ByteBufCodecs.VAR_INT, SyncPayload::epoch,
            ByteBufCodecs.FLOAT, SyncPayload::dayProgress,
            ByteBufCodecs.BOOL, SyncPayload::blizzard,
            ByteBufCodecs.VAR_INT, SyncPayload::nightInDays,
            ByteBufCodecs.BOOL, SyncPayload::nightActive,
            SyncPayload::new);

    public static SyncPayload of(WorldDays data) {
        long next = data.nextNightDay();
        int nightIn = next < 0 ? -1 : (int) Math.max(0, next - data.day());
        return new SyncPayload(data.day(), data.epoch().ordinal(), data.dayProgress(), data.blizzardActive(), nightIn, data.nightActive());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
