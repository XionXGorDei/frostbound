package dev.frostbound.escalation.heating;

import java.util.Map;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.PipeBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * A heat pipe of the heat main: hot water from a boiler or a reactor to the radiators. It joins other pipes, radiators
 * (not their front) and heat outlets. A bare copper pipe loses 1 % of the heat per block, an insulated (felt) one 0.1 %.
 */
public class HeatPipeBlock extends Block {
    public static final Map<Direction, BooleanProperty> SIDES = PipeBlock.PROPERTY_BY_DIRECTION;
    private final boolean insulated;
    private final VoxelShape[] shapes = new VoxelShape[64];

    public HeatPipeBlock(Properties properties, boolean insulated) {
        super(properties);
        this.insulated = insulated;
        BlockState state = stateDefinition.any();
        for (BooleanProperty p : SIDES.values()) state = state.setValue(p, false);
        registerDefaultState(state);
        double r = insulated ? 4 : 5;
        VoxelShape core = Block.box(r, r, r, 16 - r, 16 - r, 16 - r);
        VoxelShape[] arms = new VoxelShape[6];
        for (Direction d : Direction.values()) {
            double x0 = d.getStepX() < 0 ? 0 : d.getStepX() > 0 ? 16 - r : r;
            double x1 = d.getStepX() < 0 ? r : d.getStepX() > 0 ? 16 : 16 - r;
            double y0 = d.getStepY() < 0 ? 0 : d.getStepY() > 0 ? 16 - r : r;
            double y1 = d.getStepY() < 0 ? r : d.getStepY() > 0 ? 16 : 16 - r;
            double z0 = d.getStepZ() < 0 ? 0 : d.getStepZ() > 0 ? 16 - r : r;
            double z1 = d.getStepZ() < 0 ? r : d.getStepZ() > 0 ? 16 : 16 - r;
            arms[d.ordinal()] = Block.box(x0, y0, z0, x1, y1, z1);
        }
        for (int mask = 0; mask < 64; mask++) {
            VoxelShape s = core;
            for (Direction d : Direction.values()) if ((mask & (1 << d.ordinal())) != 0) s = Shapes.or(s, arms[d.ordinal()]);
            shapes[mask] = s.optimize();
        }
    }

    public boolean insulated() {
        return insulated;
    }

    /** Share of the heat lost in this block. */
    public double loss() {
        return insulated ? HeatingConfig.INSULATED_LOSS.get() : HeatingConfig.BARE_LOSS.get();
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        SIDES.values().forEach(builder::add);
    }

    /** Whether a pipe at some position joins {@code neighbour}, which lies towards {@code dir} from it. */
    public static boolean joins(BlockState neighbour, Direction dir) {
        if (neighbour.getBlock() instanceof HeatPipeBlock) return true;
        if (neighbour.getBlock() instanceof RadiatorBlock) return neighbour.getValue(RadiatorBlock.FACING) != dir.getOpposite();
        return neighbour.getBlock() instanceof HeatPort port && port.isHeatPort(neighbour);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        BlockState state = defaultBlockState();
        BlockPos pos = context.getClickedPos();
        for (Direction d : Direction.values()) {
            state = state.setValue(SIDES.get(d), joins(context.getLevel().getBlockState(pos.relative(d)), d));
        }
        return state;
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction dir, BlockState neighbour, LevelAccessor level, BlockPos pos,
                                     BlockPos neighbourPos) {
        return state.setValue(SIDES.get(dir), joins(neighbour, dir));
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        int mask = 0;
        for (Direction d : Direction.values()) if (state.getValue(SIDES.get(d))) mask |= 1 << d.ordinal();
        return shapes[mask];
    }

    @Override
    protected boolean propagatesSkylightDown(BlockState state, BlockGetter level, BlockPos pos) {
        return true;
    }
}
