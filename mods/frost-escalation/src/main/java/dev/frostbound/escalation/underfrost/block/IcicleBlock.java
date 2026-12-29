package dev.frostbound.escalation.underfrost.block;

import java.util.Locale;

import com.mojang.serialization.MapCodec;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.item.FallingBlockEntity;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Fallable;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * An icicle hanging from a ceiling, one to three blocks long. It cracks and falls when a player walks under it (see
 * UnderfrostEvents), when its support is broken, or when a projectile hits it, and the tip hurts whoever is below.
 * Like pointed dripstone, but only hanging, and it shatters where it lands instead of dropping.
 */
public class IcicleBlock extends Block implements Fallable {
    public static final MapCodec<IcicleBlock> CODEC = simpleCodec(IcicleBlock::new);
    public static final EnumProperty<Part> PART = EnumProperty.create("part", Part.class);
    public static final ResourceKey<DamageType> FALLING_ICICLE = ResourceKey.create(Registries.DAMAGE_TYPE, FrostEscalation.id("falling_icicle"));

    private static final VoxelShape TIP = Block.box(5, 4, 5, 11, 16, 11);
    private static final VoxelShape MIDDLE = Block.box(4, 0, 4, 12, 16, 12);
    private static final VoxelShape BASE = Block.box(3, 0, 3, 13, 16, 13);

    public enum Part implements StringRepresentable {
        TIP, MIDDLE, BASE;

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }
    }

    public IcicleBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(PART, Part.TIP));
    }

    @Override
    protected MapCodec<? extends Block> codec() {
        return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(PART);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return switch (state.getValue(PART)) {
            case TIP -> TIP;
            case MIDDLE -> MIDDLE;
            case BASE -> BASE;
        };
    }

    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        BlockPos above = pos.above();
        BlockState support = level.getBlockState(above);
        return support.is(this) || support.isFaceSturdy(level, above, Direction.DOWN);
    }

    public BlockState shaped(LevelReader level, BlockPos pos) {
        boolean below = level.getBlockState(pos.below()).is(this);
        boolean above = level.getBlockState(pos.above()).is(this);
        return defaultBlockState().setValue(PART, !below ? Part.TIP : above ? Part.MIDDLE : Part.BASE);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        BlockState state = shaped(context.getLevel(), context.getClickedPos());
        return state.canSurvive(context.getLevel(), context.getClickedPos()) ? state : null;
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction direction, BlockState neighbor, LevelAccessor level, BlockPos pos, BlockPos neighborPos) {
        if (direction == Direction.UP && !canSurvive(state, level, pos)) level.scheduleTick(pos, this, 2);
        if (direction.getAxis() != Direction.Axis.Y) return state;
        return shaped(level, pos);
    }

    @Override
    protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        fall(level, pos);
    }

    @Override
    protected void onProjectileHit(Level level, BlockState state, BlockHitResult hit, Projectile projectile) {
        if (level instanceof ServerLevel server && projectile.mayInteract(level, hit.getBlockPos())
                && projectile.getDeltaMovement().length() > 0.6) {
            crack(server, hit.getBlockPos(), 2);
        }
    }

    /** The topmost block of the icicle that contains this position. */
    public static BlockPos top(Level level, BlockPos pos) {
        BlockPos.MutableBlockPos p = pos.mutable();
        while (level.getBlockState(p.above()).getBlock() instanceof IcicleBlock) p.move(Direction.UP);
        return p.immutable();
    }

    /** Warns with a crack and a puff of frost, then drops the whole icicle after the given delay. */
    public static void crack(ServerLevel level, BlockPos pos, int delay) {
        BlockPos top = top(level, pos);
        BlockState state = level.getBlockState(top);
        if (!(state.getBlock() instanceof IcicleBlock icicle) || level.getBlockTicks().hasScheduledTick(top, icicle)) return;
        level.scheduleTick(top, icicle, delay);
        level.playSound(null, top, SoundEvents.GLASS_HIT, SoundSource.BLOCKS, 1.0f, 0.55f);
        level.playSound(null, top, SoundEvents.POINTED_DRIPSTONE_FALL, SoundSource.BLOCKS, 0.8f, 1.6f);
        level.sendParticles(new BlockParticleOption(ParticleTypes.FALLING_DUST, state), top.getX() + 0.5, top.getY() + 0.9,
                top.getZ() + 0.5, 8, 0.3, 0.1, 0.3, 0.0);
    }

    /** Turns this block and everything hanging under it into falling blocks; the tip does the damage. */
    public static void fall(ServerLevel level, BlockPos pos) {
        BlockPos.MutableBlockPos p = pos.mutable();
        int length = 0;
        while (level.getBlockState(p).getBlock() instanceof IcicleBlock && length < 8) {
            BlockState state = level.getBlockState(p);
            boolean tip = state.getValue(PART) == Part.TIP;
            FallingBlockEntity falling = FallingBlockEntity.fall(level, p, state);
            falling.disableDrop();
            length++;
            if (tip) {
                falling.setHurtsEntities(1.5f + length, 16);
                break;
            }
            p.move(Direction.DOWN);
        }
    }

    @Override
    public void onBrokenAfterFall(Level level, BlockPos pos, FallingBlockEntity fallingBlock) {
        if (!fallingBlock.isSilent()) level.levelEvent(2001, pos, Block.getId(fallingBlock.getBlockState()));
    }

    @Override
    public DamageSource getFallDamageSource(Entity entity) {
        return new DamageSource(entity.level().registryAccess().registryOrThrow(Registries.DAMAGE_TYPE).getHolderOrThrow(FALLING_ICICLE), entity);
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        if (state.getValue(PART) == Part.TIP && random.nextInt(40) == 0) {
            level.addParticle(ParticleTypes.SNOWFLAKE, pos.getX() + 0.5, pos.getY() + 0.2, pos.getZ() + 0.5, 0, -0.02, 0);
        }
    }
}
