package dev.frostbound.escalation.heating;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import dev.frostbound.escalation.net.MachineGhostsPayload;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Controller of a multiblock heat source (the boiler, the thaw reactor). Clicked with an empty hand while the blocks
 * around it are right, it forms the machine; otherwise it shows ghosts of what is missing. Formed, it opens the window.
 */
public abstract class MachineHeartBlock extends BaseEntityBlock {
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;
    public static final BooleanProperty FORMED = BooleanProperty.create("formed");
    public static final BooleanProperty LIT = BlockStateProperties.LIT;

    protected MachineHeartBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(FORMED, false).setValue(LIT, false));
    }

    public abstract Multiblock<?> multiblock();

    /** Translation key of the chat line "formed". */
    protected abstract String formedMessage();

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, FORMED, LIT);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite());
    }

    @Override
    protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override
    protected BlockState mirror(BlockState state, Mirror mirror) {
        return state.rotate(mirror.getRotation(state.getValue(FACING)));
    }

    @Override
    protected RenderShape getRenderShape(BlockState state) {
        return state.getValue(FORMED) ? RenderShape.INVISIBLE : RenderShape.MODEL;
    }

    @Override
    protected float getShadeBrightness(BlockState state, BlockGetter level, BlockPos pos) {
        return 1.0f;
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player,
                                              InteractionHand hand, BlockHitResult hit) {
        if (!state.getValue(FORMED) && !stack.isEmpty()) return ItemInteractionResult.SKIP_DEFAULT_BLOCK_INTERACTION;
        return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (level.isClientSide) return InteractionResult.SUCCESS;
        click((ServerLevel) level, pos, state, (ServerPlayer) player);
        return InteractionResult.CONSUME;
    }

    public void click(ServerLevel level, BlockPos pos, BlockState state, ServerPlayer player) {
        if (state.getValue(FORMED)) {
            if (level.getBlockEntity(pos) instanceof HeatSourceBlockEntity source) source.open(player);
            return;
        }
        Direction facing = state.getValue(FACING);
        List<Multiblock.Problem> problems = multiblock().check(level, pos, facing);
        if (problems.isEmpty()) {
            multiblock().form(level, pos, facing);
            level.playSound(null, pos, SoundEvents.ANVIL_USE, SoundSource.BLOCKS, 0.7f, 0.6f);
            level.playSound(null, pos, SoundEvents.LAVA_EXTINGUISH, SoundSource.BLOCKS, 0.6f, 0.8f);
            BlockPos c = multiblock().centre(pos, facing);
            level.sendParticles(ParticleTypes.CLOUD, c.getX() + 0.5, c.getY() + 1.5, c.getZ() + 0.5, 40, 1.8, 1.4, 1.8, 0.02);
            player.displayClientMessage(Component.translatable(formedMessage()).withStyle(ChatFormatting.GOLD), true);
            if (level.getBlockEntity(pos) instanceof HeatSourceBlockEntity source) source.onFormed();
            return;
        }
        PacketDistributor.sendToPlayer(player, MachineGhostsPayload.of(problems, 200));
        Map<Block, Integer> count = new LinkedHashMap<>();
        for (Multiblock.Problem p : problems) count.merge(p.wanted(), 1, Integer::sum);
        MutableComponent line = Component.translatable("message.frostescalation.furnace.missing").withStyle(ChatFormatting.YELLOW);
        boolean first = true;
        for (Map.Entry<Block, Integer> e : count.entrySet()) {
            line.append(Component.literal(first ? " " : ", ").withStyle(ChatFormatting.GRAY));
            line.append(e.getKey().getName().copy().withStyle(ChatFormatting.WHITE));
            line.append(Component.literal(" ×" + e.getValue()).withStyle(ChatFormatting.WHITE));
            first = false;
        }
        player.sendSystemMessage(line);
        level.playSound(null, pos, SoundEvents.CHAIN_PLACE, SoundSource.BLOCKS, 0.6f, 0.7f);
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState, boolean movedByPiston) {
        if (!state.is(newState.getBlock())) {
            if (level.getBlockEntity(pos) instanceof HeatSourceBlockEntity source) {
                source.dropContents(level, pos);
                source.forget();
            }
            if (state.getValue(FORMED)) multiblock().unform(level, pos, state.getValue(FACING), pos);
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }
}
