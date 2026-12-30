package dev.frostbound.escalation.greenhouse;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Grow lamp (фитолампа): a violet lamp on a short stem, hung from a ceiling. Full light, so the crops under it grow at
 * night and in a cellar with no sky at all.
 */
public class GrowLampBlock extends Block {
    private static final VoxelShape SHAPE = Shapes.or(Block.box(3, 4, 3, 13, 9, 13), Block.box(7, 9, 7, 9, 16, 9));

    public GrowLampBlock(Properties properties) {
        super(properties);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPE;
    }

    @Override
    protected boolean propagatesSkylightDown(BlockState state, BlockGetter level, BlockPos pos) {
        return true;
    }
}
