package dev.frostbound.escalation.station;

import javax.annotation.Nullable;

import com.mojang.serialization.MapCodec;

import dev.frostbound.escalation.heating.MachineHeartBlock;
import dev.frostbound.escalation.heating.Multiblock;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Console of the base control panel. Formed and powered, it watches every machine of the base around it; the
 * comparator reads how many of them need attention (up to 15), so an alarm can hang on it.
 */
public class ControlPanelHeartBlock extends MachineHeartBlock {
    public static final MapCodec<ControlPanelHeartBlock> CODEC = simpleCodec(ControlPanelHeartBlock::new);

    public ControlPanelHeartBlock(Properties properties) {
        super(properties);
    }

    @Override
    protected MapCodec<? extends BaseEntityBlock> codec() {
        return CODEC;
    }

    @Override
    public Multiblock<?> multiblock() {
        return Stations.PANEL_PATTERN;
    }

    @Override
    protected String formedMessage() {
        return "message.frostescalation.panel.formed";
    }

    @Override
    protected boolean hasAnalogOutputSignal(BlockState state) {
        return true;
    }

    @Override
    protected int getAnalogOutputSignal(BlockState state, Level level, BlockPos pos) {
        return level.getBlockEntity(pos) instanceof ControlPanelBlockEntity be ? Math.min(15, be.alerts()) : 0;
    }

    @Nullable
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new ControlPanelBlockEntity(pos, state);
    }

    @Nullable
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state, BlockEntityType<T> type) {
        return level.isClientSide ? null : createTickerHelper(type, Stations.PANEL_BE.get(), ControlPanelBlockEntity::serverTick);
    }
}
