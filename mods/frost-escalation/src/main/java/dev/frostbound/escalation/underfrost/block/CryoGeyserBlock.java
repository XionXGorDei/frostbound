package dev.frostbound.escalation.underfrost.block;

import javax.annotation.Nullable;

import com.mojang.serialization.MapCodec;

import dev.frostbound.escalation.underfrost.UnderfrostBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.util.RandomSource;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;

/**
 * Cryo geyser: a vent that idles, rumbles and then blows a column of freezing vapour that throws up and freezes
 * whatever stands over it. The cycle runs in {@link CryoGeyserBlockEntity}; the phase is a block state so clients see it.
 */
public class CryoGeyserBlock extends BaseEntityBlock {
    public static final MapCodec<CryoGeyserBlock> CODEC = simpleCodec(CryoGeyserBlock::new);
    public static final EnumProperty<Phase> PHASE = EnumProperty.create("phase", Phase.class);

    public CryoGeyserBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(PHASE, Phase.IDLE));
    }

    @Override
    protected MapCodec<? extends BaseEntityBlock> codec() {
        return CODEC;
    }

    @Override
    protected RenderShape getRenderShape(BlockState state) {
        return RenderShape.MODEL;
    }

    @Nullable
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new CryoGeyserBlockEntity(pos, state);
    }

    @Nullable
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state, BlockEntityType<T> type) {
        return createTickerHelper(type, UnderfrostBlocks.GEYSER_ENTITY.get(),
                level.isClientSide ? CryoGeyserBlockEntity::clientTick : CryoGeyserBlockEntity::serverTick);
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(PHASE);
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        if (state.getValue(PHASE) == Phase.IDLE && random.nextInt(3) == 0) {
            level.addParticle(ParticleTypes.WHITE_ASH, pos.getX() + 0.3 + random.nextDouble() * 0.4, pos.getY() + 1.05,
                    pos.getZ() + 0.3 + random.nextDouble() * 0.4, 0, 0.05, 0);
        }
    }

    public enum Phase implements StringRepresentable {
        IDLE("idle"), RUMBLING("rumbling"), ERUPTING("erupting");

        private final String name;

        Phase(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }
    }
}
