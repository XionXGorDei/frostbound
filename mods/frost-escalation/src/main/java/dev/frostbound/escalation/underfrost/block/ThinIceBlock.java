package dev.frostbound.escalation.underfrost.block;

import javax.annotation.Nullable;

import com.mojang.serialization.MapCodec;

import dev.frostbound.escalation.underfrost.UnderfrostBlocks;
import dev.frostbound.escalation.underfrost.UnderfrostFluids;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HalfTransparentBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.phys.AABB;

/**
 * A thin crust of ice over liquid nitrogen. Anything standing on it cracks it (slower when sneaking), three cracks and
 * it gives way into the nitrogen underneath; a hard landing breaks it at once and the cracks spread to the next
 * blocks. Left alone, cracks freeze over again. You can see the nitrogen glow through it, unlike the thick floes.
 */
public class ThinIceBlock extends HalfTransparentBlock {
    public static final MapCodec<ThinIceBlock> CODEC = simpleCodec(ThinIceBlock::new);
    public static final IntegerProperty CRACKS = BlockStateProperties.AGE_3;

    public ThinIceBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(CRACKS, 0));
    }

    @Override
    protected MapCodec<? extends HalfTransparentBlock> codec() {
        return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(CRACKS);
    }

    private static boolean weighsOn(Entity entity) {
        if (entity instanceof ItemEntity) return false;
        if (entity instanceof Player player && (player.isCreative() || player.isSpectator())) return false;
        return entity instanceof LivingEntity || entity.getBbWidth() * entity.getBbHeight() > 0.5f;
    }

    @Override
    public void stepOn(Level level, BlockPos pos, BlockState state, Entity entity) {
        if (level instanceof ServerLevel server && weighsOn(entity) && !server.getBlockTicks().hasScheduledTick(pos, this)) {
            server.scheduleTick(pos, this, entity.isSteppingCarefully() ? 30 + level.random.nextInt(20) : 8 + level.random.nextInt(8));
        }
        super.stepOn(level, pos, state, entity);
    }

    @Override
    public void fallOn(Level level, BlockState state, BlockPos pos, Entity entity, float fallDistance) {
        if (level instanceof ServerLevel server && weighsOn(entity) && fallDistance > 2.0f) shatter(server, pos, true);
        super.fallOn(level, state, pos, entity, fallDistance);
    }

    @Override
    protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        int cracks = state.getValue(CRACKS);
        if (cracks >= 3) {
            shatter(level, pos, true);
            return;
        }
        level.setBlock(pos, state.setValue(CRACKS, cracks + 1), 2);
        level.playSound(null, pos, SoundEvents.GLASS_HIT, SoundSource.BLOCKS, 0.9f, 0.6f + cracks * 0.15f);
        if (cracks == 2) level.playSound(null, pos, SoundEvents.GLASS_BREAK, SoundSource.BLOCKS, 0.35f, 1.8f);
        AABB top = new AABB(pos.above()).inflate(-0.05, 0.0, -0.05).setMinY(pos.getY() + 0.9);
        if (!level.getEntitiesOfClass(Entity.class, top, ThinIceBlock::weighsOn).isEmpty()) {
            boolean careful = level.getEntitiesOfClass(Entity.class, top, e -> weighsOn(e) && !e.isSteppingCarefully()).isEmpty();
            level.scheduleTick(pos, this, careful ? 30 + random.nextInt(20) : 8 + random.nextInt(8));
        }
    }

    @Override
    protected boolean isRandomlyTicking(BlockState state) {
        return state.getValue(CRACKS) > 0;
    }

    @Override
    protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        if (!level.getBlockTicks().hasScheduledTick(pos, this)) level.setBlock(pos, state.setValue(CRACKS, state.getValue(CRACKS) - 1), 2);
    }

    /** Breaks through: nitrogen where it floated on nitrogen, air elsewhere; the cracks run on into the neighbours. */
    public void shatter(ServerLevel level, BlockPos pos, boolean spread) {
        level.levelEvent(2001, pos, Block.getId(level.getBlockState(pos)));
        level.setBlock(pos, below(level, pos), 3);
        if (!spread) return;
        for (Direction d : Direction.Plane.HORIZONTAL) {
            BlockPos next = pos.relative(d);
            BlockState state = level.getBlockState(next);
            if (state.is(this) && level.random.nextInt(3) > 0 && !level.getBlockTicks().hasScheduledTick(next, this)) {
                level.setBlock(next, state.setValue(CRACKS, Math.min(3, state.getValue(CRACKS) + 1)), 2);
                level.scheduleTick(next, this, 4 + level.random.nextInt(10));
            }
        }
    }

    private static BlockState below(Level level, BlockPos pos) {
        boolean overNitrogen = level.getFluidState(pos.below()).getFluidType() == UnderfrostFluids.NITROGEN_TYPE.get();
        return overNitrogen ? UnderfrostBlocks.LIQUID_NITROGEN.get().defaultBlockState() : net.minecraft.world.level.block.Blocks.AIR.defaultBlockState();
    }

    @Override
    public void playerDestroy(Level level, Player player, BlockPos pos, BlockState state, @Nullable BlockEntity te, ItemStack stack) {
        super.playerDestroy(level, player, pos, state, te, stack);
        if (level.getBlockState(pos).isAir()) level.setBlockAndUpdate(pos, below(level, pos));
    }
}
