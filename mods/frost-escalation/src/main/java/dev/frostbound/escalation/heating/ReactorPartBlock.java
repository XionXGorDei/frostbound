package dev.frostbound.escalation.heating;

import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;

/** A block of the formed thaw reactor. Its heat outlets are where heat pipes join. */
public class ReactorPartBlock extends MachinePartBlock<ReactorKind> implements HeatPort {
    public static final EnumProperty<ReactorKind> KIND = EnumProperty.create("kind", ReactorKind.class);

    public ReactorPartBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(KIND, ReactorKind.CASING));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(KIND);
    }

    @Override
    public EnumProperty<ReactorKind> kindProperty() {
        return KIND;
    }

    @Override
    public Multiblock<ReactorKind> multiblock() {
        return Heating.REACTOR_PATTERN;
    }

    @Override
    public boolean isHeatPort(BlockState state) {
        return state.getValue(KIND) == ReactorKind.OUTLET;
    }
}
