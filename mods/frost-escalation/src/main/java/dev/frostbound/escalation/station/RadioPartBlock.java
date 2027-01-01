package dev.frostbound.escalation.station;

import dev.frostbound.escalation.heating.MachinePartBlock;
import dev.frostbound.escalation.heating.Multiblock;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/** The footing or a guy anchor of the formed radio mast (the sections stay their own blocks). */
public class RadioPartBlock extends MachinePartBlock<RadioKind> {
    public static final EnumProperty<RadioKind> KIND = EnumProperty.create("kind", RadioKind.class);
    private static final VoxelShape ANCHOR = Block.box(3, 0, 3, 13, 8, 13);

    public RadioPartBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(KIND, RadioKind.FOOTING));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(KIND);
    }

    @Override
    public EnumProperty<RadioKind> kindProperty() {
        return KIND;
    }

    @Override
    public Multiblock<RadioKind> multiblock() {
        return Stations.RADIO_PATTERN;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return state.getValue(KIND) == RadioKind.ANCHOR ? ANCHOR : super.getShape(state, level, pos, context);
    }
}
