package dev.frostbound.escalation.heating;

import dev.frostbound.escalation.furnace.FlueBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/** A block of the formed boiler house. Its heat outlets are where heat pipes join. */
public class BoilerPartBlock extends MachinePartBlock<BoilerKind> implements HeatPort {
    public static final EnumProperty<BoilerKind> KIND = EnumProperty.create("kind", BoilerKind.class);

    public BoilerPartBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(KIND, BoilerKind.PLATE));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(KIND);
    }

    @Override
    public EnumProperty<BoilerKind> kindProperty() {
        return KIND;
    }

    @Override
    public Multiblock<BoilerKind> multiblock() {
        return Heating.BOILER_PATTERN;
    }

    @Override
    public boolean isHeatPort(BlockState state) {
        return state.getValue(KIND) == BoilerKind.OUTLET;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return state.getValue(KIND) == BoilerKind.FLUE ? FlueBlock.SHAPE : super.getShape(state, level, pos, context);
    }
}
