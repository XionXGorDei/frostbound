package dev.frostbound.escalation.station;

import javax.annotation.Nullable;

import com.mojang.serialization.MapCodec;

import dev.frostbound.escalation.heating.MachineHeartBlock;
import dev.frostbound.escalation.heating.Multiblock;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * The radio station at the foot of the radio mast. Formed, it finds the ruins within the mast's range, draws maps to
 * them, calls a traders' caravan now and then, and carries the warnings of a weather station nearby to everyone in
 * its range.
 */
public class RadioHeartBlock extends MachineHeartBlock {
    public static final MapCodec<RadioHeartBlock> CODEC = simpleCodec(RadioHeartBlock::new);
    private static final VoxelShape SHAPE = Block.box(1, 0, 1, 15, 15, 15);

    public RadioHeartBlock(Properties properties) {
        super(properties);
    }

    @Override
    protected MapCodec<? extends BaseEntityBlock> codec() {
        return CODEC;
    }

    @Override
    public Multiblock<?> multiblock() {
        return Stations.RADIO_PATTERN;
    }

    @Override
    protected String formedMessage() {
        return "message.frostescalation.radio.formed";
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPE;
    }

    @Nullable
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new RadioBlockEntity(pos, state);
    }

    @Nullable
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state, BlockEntityType<T> type) {
        return level.isClientSide ? null : createTickerHelper(type, Stations.RADIO_BE.get(), RadioBlockEntity::serverTick);
    }
}
