package dev.frostbound.escalation.net;

import java.util.List;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.furnace.FurnacePattern;
import net.minecraft.core.BlockPos;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;

/**
 * Server → one client: ghosts of the blocks a furnace still lacks (positions and which part, by PartKind ordinal),
 * shown for {@code ticks}.
 */
public record FurnaceGhostsPayload(List<BlockPos> positions, List<Integer> kinds, int ticks) implements CustomPacketPayload {
    public static final Type<FurnaceGhostsPayload> TYPE = new Type<>(FrostEscalation.id("furnace_ghosts"));
    public static final StreamCodec<FriendlyByteBuf, FurnaceGhostsPayload> CODEC = StreamCodec.composite(
            BlockPos.STREAM_CODEC.apply(ByteBufCodecs.list()), FurnaceGhostsPayload::positions,
            ByteBufCodecs.VAR_INT.apply(ByteBufCodecs.list()), FurnaceGhostsPayload::kinds,
            ByteBufCodecs.VAR_INT, FurnaceGhostsPayload::ticks,
            FurnaceGhostsPayload::new);

    public static FurnaceGhostsPayload of(List<FurnacePattern.Problem> problems, int ticks) {
        return new FurnaceGhostsPayload(problems.stream().map(FurnacePattern.Problem::pos).toList(),
                problems.stream().map(p -> p.wanted().ordinal()).toList(), ticks);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
