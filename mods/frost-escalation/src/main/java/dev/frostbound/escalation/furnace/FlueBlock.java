package dev.frostbound.escalation.furnace;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/** An iron flue pipe, half a block wide. Stacked on the furnace it leads the smoke up through a roof. */
public class FlueBlock extends Block {
    public static final VoxelShape SHAPE = Block.box(4, 0, 4, 12, 16, 12);

    public FlueBlock(Properties properties) {
        super(properties);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPE;
    }
}
