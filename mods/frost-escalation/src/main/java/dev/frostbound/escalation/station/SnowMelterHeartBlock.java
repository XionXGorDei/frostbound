package dev.frostbound.escalation.station;

import javax.annotation.Nullable;

import com.mojang.serialization.MapCodec;

import dev.frostbound.escalation.heating.MachineHeartBlock;
import dev.frostbound.escalation.heating.Multiblock;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.util.RandomSource;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;
import net.neoforged.neoforge.fluids.FluidUtil;

/**
 * Heart of the snow melter: the fire door in the middle of the firebox. Formed, it burns fuel (or takes the warmth of
 * the room it stands in) and melts the snow and ice of its hopper into water. A bucket filled on it takes water.
 */
public class SnowMelterHeartBlock extends MachineHeartBlock {
    public static final MapCodec<SnowMelterHeartBlock> CODEC = simpleCodec(SnowMelterHeartBlock::new);

    public SnowMelterHeartBlock(Properties properties) {
        super(properties);
    }

    @Override
    protected MapCodec<? extends BaseEntityBlock> codec() {
        return CODEC;
    }

    @Override
    public Multiblock<?> multiblock() {
        return Stations.MELTER_PATTERN;
    }

    @Override
    protected String formedMessage() {
        return "message.frostescalation.melter.formed";
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player,
                                              InteractionHand hand, BlockHitResult hit) {
        if (state.getValue(FORMED) && level.getBlockEntity(pos) instanceof SnowMelterBlockEntity melter && !melter.frozen()
                && FluidUtil.interactWithFluidHandler(player, hand, melter.output())) {
            return ItemInteractionResult.sidedSuccess(level.isClientSide);
        }
        return super.useItemOn(stack, state, level, pos, player, hand, hit);
    }

    @Nullable
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new SnowMelterBlockEntity(pos, state);
    }

    @Nullable
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state, BlockEntityType<T> type) {
        return level.isClientSide ? null : createTickerHelper(type, Stations.MELTER_BE.get(), SnowMelterBlockEntity::serverTick);
    }

    /** Smoke from the stub on the back corner while the fire burns, steam from the bowl while it melts. */
    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        if (!state.getValue(FORMED) || !(level.getBlockEntity(pos) instanceof SnowMelterBlockEntity melter)) return;
        var facing = state.getValue(FACING);
        if (state.getValue(LIT) && random.nextFloat() < 0.6f) {
            // the stub stands at (45.5, 57, 45.5) px of the structure, the heart's centre at (24, 0, 8)
            var p = Stations.point(pos, facing, 21.5, 57, 37.5);
            level.addParticle(ParticleTypes.CAMPFIRE_COSY_SMOKE, p.x, p.y, p.z, 0, 0.05, 0);
        }
        if (melter.clientWorking() && random.nextFloat() < 0.5f) {
            var p = Stations.point(pos, facing, (random.nextDouble() - 0.5) * 36, 47, 16 + (random.nextDouble() - 0.5) * 36);
            level.addParticle(ParticleTypes.CLOUD, p.x, p.y, p.z, 0, 0.03, 0);
        }
    }
}
