package dev.frostbound.escalation.station;

import dev.frostbound.escalation.heating.MachinePartBlock;
import dev.frostbound.escalation.heating.Multiblock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;

/** A block of the formed snow melter. The vat gives water to pipes, the hopper takes snow, the firebrick takes fuel. */
public class SnowMelterPartBlock extends MachinePartBlock<MelterKind> {
    public static final EnumProperty<MelterKind> KIND = EnumProperty.create("kind", MelterKind.class);

    public SnowMelterPartBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(KIND, MelterKind.TANK));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(KIND);
    }

    @Override
    public EnumProperty<MelterKind> kindProperty() {
        return KIND;
    }

    @Override
    public Multiblock<MelterKind> multiblock() {
        return Stations.MELTER_PATTERN;
    }
}
