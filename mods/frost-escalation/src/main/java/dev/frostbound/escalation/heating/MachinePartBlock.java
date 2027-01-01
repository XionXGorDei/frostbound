package dev.frostbound.escalation.heating;

import javax.annotation.Nullable;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.BlockHitResult;

/**
 * A block of a formed machine: invisible (the heart's renderer draws the machine), remembers which block it was built
 * from, opens the window when clicked and takes the machine apart when broken.
 */
public abstract class MachinePartBlock<K extends Enum<K> & StringRepresentable & Multiblock.Kind> extends Block {
    protected MachinePartBlock(Properties properties) {
        super(properties);
    }

    public abstract EnumProperty<K> kindProperty();

    public abstract Multiblock<K> multiblock();

    @Override
    protected RenderShape getRenderShape(BlockState state) {
        return RenderShape.INVISIBLE;
    }

    @Override
    protected boolean propagatesSkylightDown(BlockState state, BlockGetter level, BlockPos pos) {
        return true;
    }

    @Override
    protected float getShadeBrightness(BlockState state, BlockGetter level, BlockPos pos) {
        return 1.0f;
    }

    @Override
    public ItemStack getCloneItemStack(LevelReader level, BlockPos pos, BlockState state) {
        return new ItemStack(state.getValue(kindProperty()).block());
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player,
                                              InteractionHand hand, BlockHitResult hit) {
        return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (level.isClientSide) return InteractionResult.SUCCESS;
        if (machineOf(level, pos) instanceof FormedMachine machine) machine.open((ServerPlayer) player);
        return InteractionResult.CONSUME;
    }

    @Nullable
    public HeatSourceBlockEntity sourceOf(Level level, BlockPos pos) {
        return machineOf(level, pos) instanceof HeatSourceBlockEntity source ? source : null;
    }

    /** The block entity of the formed heart this part belongs to. */
    @Nullable
    public BlockEntity machineOf(Level level, BlockPos pos) {
        BlockPos heart = multiblock().findHeart(level, pos);
        return heart == null ? null : level.getBlockEntity(heart);
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState, boolean movedByPiston) {
        if (!state.is(newState.getBlock()) && !Multiblock.busy()) {
            BlockPos heart = multiblock().findHeart(level, pos);
            if (heart != null) {
                multiblock().unform(level, heart, level.getBlockState(heart).getValue(MachineHeartBlock.FACING), pos);
            }
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }
}
