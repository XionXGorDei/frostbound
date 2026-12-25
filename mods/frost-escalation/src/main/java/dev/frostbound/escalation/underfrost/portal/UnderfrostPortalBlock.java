package dev.frostbound.escalation.underfrost.portal;

import java.util.Optional;

import javax.annotation.Nullable;

import org.slf4j.Logger;

import com.mojang.logging.LogUtils;

import dev.frostbound.escalation.underfrost.Underfrost;
import net.minecraft.BlockUtil;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.protocol.game.ClientboundSoundPacket;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityDimensions;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Portal;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.level.border.WorldBorder;
import net.minecraft.world.level.dimension.DimensionType;
import net.minecraft.world.level.portal.DimensionTransition;
import net.minecraft.world.level.portal.PortalShape;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * The Underfrost portal: works like a nether portal (stand inside, 1:8 coordinates, the other side is found or built),
 * but links the overworld with the Underfrost. Its screen effect is drawn by the client (PortalOverlay), not vanilla's.
 */
public class UnderfrostPortalBlock extends Block implements Portal {
    public static final EnumProperty<Direction.Axis> AXIS = BlockStateProperties.HORIZONTAL_AXIS;
    private static final Logger LOGGER = LogUtils.getLogger();
    private static final VoxelShape X_AXIS_AABB = Block.box(0.0, 0.0, 6.0, 16.0, 16.0, 10.0);
    private static final VoxelShape Z_AXIS_AABB = Block.box(6.0, 0.0, 0.0, 10.0, 16.0, 16.0);

    public UnderfrostPortalBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(AXIS, Direction.Axis.X));
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return state.getValue(AXIS) == Direction.Axis.Z ? Z_AXIS_AABB : X_AXIS_AABB;
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction facing, BlockState facingState, LevelAccessor level, BlockPos pos, BlockPos facingPos) {
        Direction.Axis facingAxis = facing.getAxis();
        Direction.Axis axis = state.getValue(AXIS);
        boolean sideways = axis != facingAxis && facingAxis.isHorizontal();
        return !sideways && !facingState.is(this) && !new CryoPortalShape(level, pos, axis).isComplete()
                ? net.minecraft.world.level.block.Blocks.AIR.defaultBlockState()
                : super.updateShape(state, facing, facingState, level, pos, facingPos);
    }

    @Override
    protected void entityInside(BlockState state, Level level, BlockPos pos, Entity entity) {
        if (entity.canUsePortal(false)) entity.setAsInsidePortal(this, pos);
    }

    @Override
    public int getPortalTransitionTime(ServerLevel level, Entity entity) {
        return entity instanceof Player player
                ? Math.max(1, level.getGameRules().getInt(player.getAbilities().invulnerable
                        ? GameRules.RULE_PLAYERS_NETHER_PORTAL_CREATIVE_DELAY : GameRules.RULE_PLAYERS_NETHER_PORTAL_DEFAULT_DELAY))
                : 0;
    }

    @Nullable
    @Override
    public DimensionTransition getPortalDestination(ServerLevel level, Entity entity, BlockPos pos) {
        ResourceKey<Level> targetKey = Underfrost.is(level) ? Level.OVERWORLD : Underfrost.LEVEL;
        ServerLevel target = level.getServer().getLevel(targetKey);
        if (target == null) return null;
        boolean intoUnderfrost = targetKey == Underfrost.LEVEL;
        WorldBorder border = target.getWorldBorder();
        double scale = DimensionType.getTeleportationScale(level.dimensionType(), target.dimensionType());
        BlockPos exit = border.clampToBounds(entity.getX() * scale, entity.getY(), entity.getZ() * scale);
        return getExitPortal(target, entity, pos, exit, intoUnderfrost, border);
    }

    @Nullable
    private DimensionTransition getExitPortal(ServerLevel level, Entity entity, BlockPos pos, BlockPos exit, boolean intoUnderfrost, WorldBorder border) {
        UnderfrostPortalForcer forcer = new UnderfrostPortalForcer(level);
        Optional<BlockPos> found = forcer.findClosestPortalPosition(exit, intoUnderfrost, border);
        BlockUtil.FoundRectangle rectangle;
        DimensionTransition.PostDimensionTransition after;
        if (found.isPresent()) {
            BlockPos portalPos = found.get();
            BlockState portalState = level.getBlockState(portalPos);
            rectangle = BlockUtil.getLargestRectangleAround(portalPos, portalState.getValue(BlockStateProperties.HORIZONTAL_AXIS),
                    CryoPortalShape.MAX_WIDTH, Direction.Axis.Y, CryoPortalShape.MAX_HEIGHT, p -> level.getBlockState(p) == portalState);
            after = UnderfrostPortalBlock::playTravelSound;
            after = after.then(e -> e.placePortalTicket(portalPos));
        } else {
            Direction.Axis axis = entity.level().getBlockState(pos).getOptionalValue(AXIS).orElse(Direction.Axis.X);
            Optional<BlockUtil.FoundRectangle> created = forcer.createPortal(exit, axis);
            if (created.isEmpty()) {
                LOGGER.error("Unable to create an Underfrost portal near {}, likely outside the world border", exit);
                return null;
            }
            rectangle = created.get();
            after = UnderfrostPortalBlock::playTravelSound;
            after = after.then(DimensionTransition.PLACE_PORTAL_TICKET);
        }
        return transitionFromExit(entity, pos, rectangle, level, after);
    }

    private static void playTravelSound(Entity entity) {
        if (entity instanceof ServerPlayer player) {
            player.connection.send(new ClientboundSoundPacket(BuiltInRegistries.SOUND_EVENT.wrapAsHolder(SoundEvents.PORTAL_TRAVEL), SoundSource.AMBIENT,
                    player.getX(), player.getY(), player.getZ(), 0.35f, 1.45f, player.getRandom().nextLong()));
            player.connection.send(new ClientboundSoundPacket(BuiltInRegistries.SOUND_EVENT.wrapAsHolder(SoundEvents.AMETHYST_BLOCK_RESONATE), SoundSource.AMBIENT,
                    player.getX(), player.getY(), player.getZ(), 1.0f, 0.6f, player.getRandom().nextLong()));
        }
    }

    private static DimensionTransition transitionFromExit(Entity entity, BlockPos pos, BlockUtil.FoundRectangle rectangle, ServerLevel level,
                                                          DimensionTransition.PostDimensionTransition after) {
        BlockState state = entity.level().getBlockState(pos);
        Direction.Axis axis;
        Vec3 offset;
        if (state.hasProperty(BlockStateProperties.HORIZONTAL_AXIS)) {
            axis = state.getValue(BlockStateProperties.HORIZONTAL_AXIS);
            BlockUtil.FoundRectangle entry = BlockUtil.getLargestRectangleAround(pos, axis, CryoPortalShape.MAX_WIDTH, Direction.Axis.Y,
                    CryoPortalShape.MAX_HEIGHT, p -> entity.level().getBlockState(p) == state);
            offset = entity.getRelativePortalPosition(axis, entry);
        } else {
            axis = Direction.Axis.X;
            offset = new Vec3(0.5, 0.0, 0.0);
        }
        BlockPos corner = rectangle.minCorner;
        Direction.Axis exitAxis = level.getBlockState(corner).getOptionalValue(BlockStateProperties.HORIZONTAL_AXIS).orElse(Direction.Axis.X);
        EntityDimensions dims = entity.getDimensions(entity.getPose());
        int turn = axis == exitAxis ? 0 : 90;
        Vec3 speed = entity.getDeltaMovement();
        Vec3 exitSpeed = axis == exitAxis ? speed : new Vec3(speed.z, speed.y, -speed.x);
        double along = dims.width() / 2.0 + (rectangle.axis1Size - dims.width()) * offset.x();
        double up = (rectangle.axis2Size - dims.height()) * offset.y();
        double across = 0.5 + offset.z();
        boolean xAxis = exitAxis == Direction.Axis.X;
        Vec3 target = new Vec3(corner.getX() + (xAxis ? along : across), corner.getY() + up, corner.getZ() + (xAxis ? across : along));
        Vec3 free = PortalShape.findCollisionFreePosition(target, level, entity, dims);
        return new DimensionTransition(level, free, exitSpeed, entity.getYRot() + turn, entity.getXRot(), after);
    }

    @Override
    public Portal.Transition getLocalTransition() {
        return Portal.Transition.NONE;
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        if (random.nextInt(100) == 0) {
            level.playLocalSound(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, SoundEvents.PORTAL_AMBIENT, SoundSource.BLOCKS,
                    0.35f, random.nextFloat() * 0.3f + 1.5f, false);
        }
        if (random.nextInt(140) == 0) {
            level.playLocalSound(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.BLOCKS,
                    0.6f, random.nextFloat() * 0.4f + 0.8f, false);
        }
        for (int i = 0; i < 2; i++) {
            double x = pos.getX() + random.nextDouble();
            double y = pos.getY() + random.nextDouble();
            double z = pos.getZ() + random.nextDouble();
            int side = random.nextInt(2) * 2 - 1;
            double dx = 0, dz = 0;
            if (!level.getBlockState(pos.west()).is(this) && !level.getBlockState(pos.east()).is(this)) {
                x = pos.getX() + 0.5 + 0.25 * side;
                dx = random.nextFloat() * 0.1f * side;
            } else {
                z = pos.getZ() + 0.5 + 0.25 * side;
                dz = random.nextFloat() * 0.1f * side;
            }
            level.addParticle(random.nextInt(10) == 0 ? ParticleTypes.END_ROD : ParticleTypes.SNOWFLAKE, x, y, z, dx, 0.02, dz);
        }
    }

    @Override
    public ItemStack getCloneItemStack(LevelReader level, BlockPos pos, BlockState state) {
        return ItemStack.EMPTY;
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return switch (rotation) {
            case COUNTERCLOCKWISE_90, CLOCKWISE_90 -> state.setValue(AXIS, state.getValue(AXIS) == Direction.Axis.X ? Direction.Axis.Z : Direction.Axis.X);
            default -> state;
        };
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(AXIS);
    }
}
