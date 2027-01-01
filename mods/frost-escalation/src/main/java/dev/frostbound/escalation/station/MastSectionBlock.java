package dev.frostbound.escalation.station;

import net.minecraft.core.BlockPos;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * A lattice section of the radio mast, painted in bands like a real tower: red on every other height, white between.
 * It stays itself in the formed mast; breaking one of the six lowest takes the mast apart.
 */
public class MastSectionBlock extends Block {
    public static final BooleanProperty RED = BooleanProperty.create("red");
    private static final VoxelShape SHAPE = Block.box(2, 0, 2, 14, 16, 14);

    public MastSectionBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(RED, false));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(RED);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return defaultBlockState().setValue(RED, Math.floorMod(context.getClickedPos().getY(), 2) == 0);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPE;
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState, boolean movedByPiston) {
        if (!state.is(newState.getBlock()) && !level.isClientSide) {
            BlockPos heart = Stations.RADIO_PATTERN.findHeart(level, pos);
            if (heart != null) {
                Stations.RADIO_PATTERN.unform(level, heart, level.getBlockState(heart).getValue(RadioHeartBlock.FACING), pos);
            }
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }
}
