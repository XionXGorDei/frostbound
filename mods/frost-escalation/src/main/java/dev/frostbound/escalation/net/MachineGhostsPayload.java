package dev.frostbound.escalation.net;

import java.util.List;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.heating.Multiblock;
import net.minecraft.core.BlockPos;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.world.level.block.Block;

/** Server → one client: ghosts of the blocks a machine still lacks (positions and block state ids), for {@code ticks}. */
public record MachineGhostsPayload(List<BlockPos> positions, List<Integer> states, int ticks) implements CustomPacketPayload {
    public static final Type<MachineGhostsPayload> TYPE = new Type<>(FrostEscalation.id("machine_ghosts"));
    public static final StreamCodec<FriendlyByteBuf, MachineGhostsPayload> CODEC = StreamCodec.composite(
            BlockPos.STREAM_CODEC.apply(ByteBufCodecs.list()), MachineGhostsPayload::positions,
            ByteBufCodecs.VAR_INT.apply(ByteBufCodecs.list()), MachineGhostsPayload::states,
            ByteBufCodecs.VAR_INT, MachineGhostsPayload::ticks,
            MachineGhostsPayload::new);

    public static MachineGhostsPayload of(List<Multiblock.Problem> problems, int ticks) {
        return new MachineGhostsPayload(problems.stream().map(Multiblock.Problem::pos).toList(),
                problems.stream().map(p -> Block.getId(p.wanted().defaultBlockState())).toList(), ticks);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
