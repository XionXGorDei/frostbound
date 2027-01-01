package dev.frostbound.escalation.station;

import dev.frostbound.escalation.heating.MachinePartBlock;
import dev.frostbound.escalation.heating.Multiblock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;

/** A desk block or a screen of the formed base control panel. */
public class ControlPanelPartBlock extends MachinePartBlock<ControlKind> {
    public static final EnumProperty<ControlKind> KIND = EnumProperty.create("kind", ControlKind.class);

    public ControlPanelPartBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(KIND, ControlKind.DESK));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(KIND);
    }

    @Override
    public EnumProperty<ControlKind> kindProperty() {
        return KIND;
    }

    @Override
    public Multiblock<ControlKind> multiblock() {
        return Stations.PANEL_PATTERN;
    }
}
