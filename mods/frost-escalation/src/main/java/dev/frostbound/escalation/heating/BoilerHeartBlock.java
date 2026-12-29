package dev.frostbound.escalation.heating;

import javax.annotation.Nullable;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;

/** Heart of the boiler house (furnace II): the fire door in the middle of the firebox. Formed, it burns solid and liquid fuel and sends heat down the heat main. */
public class BoilerHeartBlock extends MachineHeartBlock {
    public static final MapCodec<BoilerHeartBlock> CODEC = simpleCodec(BoilerHeartBlock::new);

    public BoilerHeartBlock(Properties properties) {
        super(properties);
    }

    @Override
    protected MapCodec<? extends BaseEntityBlock> codec() {
        return CODEC;
    }

    @Override
    public Multiblock<?> multiblock() {
        return Heating.BOILER_PATTERN;
    }

    @Override
    protected String formedMessage() {
        return "message.frostescalation.boiler.formed";
    }

    @Nullable
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new BoilerBlockEntity(pos, state);
    }

    @Nullable
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state, BlockEntityType<T> type) {
        return level.isClientSide ? null : createTickerHelper(type, Heating.BOILER_BE.get(), HeatSourceBlockEntity::serverTick);
    }
}
