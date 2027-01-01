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

/** A block of the formed weather station: as thin as what is drawn there (the mast is a pole, not a wall). */
public class WeatherStationPartBlock extends MachinePartBlock<WeatherKind> {
    public static final EnumProperty<WeatherKind> KIND = EnumProperty.create("kind", WeatherKind.class);

    public WeatherStationPartBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(KIND, WeatherKind.MAST));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(KIND);
    }

    @Override
    public EnumProperty<WeatherKind> kindProperty() {
        return KIND;
    }

    @Override
    public Multiblock<WeatherKind> multiblock() {
        return Stations.WEATHER_PATTERN;
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return Stations.weatherShape(state.getValue(KIND));
    }
}
