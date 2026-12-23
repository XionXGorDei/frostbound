package dev.frostbound.escalation.net;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/** Server → one client: entering or leaving the eye of the storm around a tier 3 ruin. */
public record StormPayload(boolean active) implements CustomPacketPayload {
    public static final Type<StormPayload> TYPE = new Type<>(FrostEscalation.id("storm"));
    public static final StreamCodec<FriendlyByteBuf, StormPayload> CODEC =
            StreamCodec.composite(ByteBufCodecs.BOOL, StormPayload::active, StormPayload::new);

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
