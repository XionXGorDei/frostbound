package dev.frostbound.escalation.furnace;

import java.util.EnumMap;
import java.util.List;
import java.util.Map;

import javax.annotation.Nullable;

import com.mojang.serialization.MapCodec;

import dev.frostbound.escalation.net.FurnaceGhostsPayload;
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
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.phys.BlockHitResult;

/**
 * The heart of the furnace (it holds the thermal element): the controller block. Clicked while the blocks around it
 * are right, it forms the furnace; otherwise it shows ghosts of what is missing. Formed, it opens the furnace window,
 * and its block entity runs the fire and the heat of the room.
 */
public class FurnaceHeartBlock extends BaseEntityBlock {
    public static final MapCodec<FurnaceHeartBlock> CODEC = simpleCodec(FurnaceHeartBlock::new);
    public static final DirectionProperty FACING = HorizontalDirectionalBlock.FACING;
    public static final BooleanProperty FORMED = BooleanProperty.create("formed");
    public static final BooleanProperty LIT = BlockStateProperties.LIT;

    public FurnaceHeartBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH).setValue(FORMED, false).setValue(LIT, false));
    }

    @Override
    protected MapCodec<? extends BaseEntityBlock> codec() {
        return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, FORMED, LIT);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        // the front (the porthole) looks at the player who places it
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
        // formed: the renderer of the block entity draws the whole machine
        return state.getValue(FORMED) ? RenderShape.INVISIBLE : RenderShape.MODEL;
    }

    @Override
    protected float getShadeBrightness(BlockState state, net.minecraft.world.level.BlockGetter level, BlockPos pos) {
        return 1.0f;
    }

    @Nullable
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new SettlementFurnaceBlockEntity(pos, state);
    }

    @Nullable
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state, BlockEntityType<T> type) {
        return level.isClientSide
                ? createTickerHelper(type, Furnaces.FURNACE.get(), SettlementFurnaceBlockEntity::clientTick)
                : createTickerHelper(type, Furnaces.FURNACE.get(), SettlementFurnaceBlockEntity::serverTick);
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player,
                                              InteractionHand hand, BlockHitResult hit) {
        if (!state.getValue(FORMED) && !stack.isEmpty()) {
            // building around an unformed heart: let the held block be placed
            return ItemInteractionResult.SKIP_DEFAULT_BLOCK_INTERACTION;
        }
        return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (level.isClientSide) return InteractionResult.SUCCESS;
        click((ServerLevel) level, pos, state, (ServerPlayer) player);
        return InteractionResult.CONSUME;
    }

    /** A click with an empty hand: open the formed furnace, or try to form it. */
    static void click(ServerLevel level, BlockPos pos, BlockState state, ServerPlayer player) {
        if (state.getValue(FORMED)) {
            if (level.getBlockEntity(pos) instanceof SettlementFurnaceBlockEntity furnace) furnace.open(player);
            return;
        }
        tryForm(level, pos, state, player);
    }

    private static void tryForm(ServerLevel level, BlockPos pos, BlockState state, ServerPlayer player) {
        Direction facing = state.getValue(FACING);
        List<FurnacePattern.Problem> problems = FurnacePattern.check(level, pos, facing);
        if (problems.isEmpty()) {
            FurnacePattern.form(level, pos, facing);
            level.playSound(null, pos, SoundEvents.ANVIL_USE, SoundSource.BLOCKS, 0.7f, 0.6f);
            level.playSound(null, pos, SoundEvents.LAVA_EXTINGUISH, SoundSource.BLOCKS, 0.6f, 0.8f);
            BlockPos centre = FurnacePattern.centre(pos, facing);
            level.sendParticles(ParticleTypes.CLOUD, centre.getX() + 0.5, centre.getY() + 1.5, centre.getZ() + 0.5, 30, 1.2, 1.2, 1.2, 0.02);
            player.displayClientMessage(Component.translatable("message.frostescalation.furnace.formed").withStyle(ChatFormatting.GOLD), true);
            if (level.getBlockEntity(pos) instanceof SettlementFurnaceBlockEntity furnace) furnace.onFormed();
            return;
        }
        // ghosts of the missing blocks for ten seconds, and a short list in chat
        net.neoforged.neoforge.network.PacketDistributor.sendToPlayer(player, FurnaceGhostsPayload.of(problems, 200));
        Map<PartKind, Integer> count = new EnumMap<>(PartKind.class);
        for (FurnacePattern.Problem p : problems) count.merge(p.wanted(), 1, Integer::sum);
        MutableComponent line = Component.translatable("message.frostescalation.furnace.missing").withStyle(ChatFormatting.YELLOW);
        boolean first = true;
        for (Map.Entry<PartKind, Integer> e : count.entrySet()) {
            line.append(Component.literal(first ? " " : ", ").withStyle(ChatFormatting.GRAY));
            line.append(e.getKey().block().getName().copy().withStyle(ChatFormatting.WHITE));
            line.append(Component.literal(" ×" + e.getValue()).withStyle(ChatFormatting.WHITE));
            first = false;
        }
        player.sendSystemMessage(line);
        level.playSound(null, pos, SoundEvents.CHAIN_PLACE, SoundSource.BLOCKS, 0.6f, 0.7f);
    }

    @Override
    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState, boolean movedByPiston) {
        if (!state.is(newState.getBlock())) {
            if (level.getBlockEntity(pos) instanceof SettlementFurnaceBlockEntity furnace) {
                furnace.dropContents(level, pos);
                furnace.forget();
            }
            if (state.getValue(FORMED)) FurnacePattern.unform(level, pos, state.getValue(FACING), pos);
        }
        super.onRemove(state, level, pos, newState, movedByPiston);
    }
}
