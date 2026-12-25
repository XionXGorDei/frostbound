package dev.frostbound.escalation.underfrost.item;

import java.util.List;

import dev.frostbound.escalation.underfrost.UnderfrostItems;
import dev.frostbound.escalation.underfrost.block.NitrogenBlock;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ItemUtils;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.gameevent.GameEvent;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/** An empty insulated bucket: the only bucket that holds liquid nitrogen. It picks up nothing else. */
public class InsulatedBucketItem extends Item {
    public InsulatedBucketItem(Properties properties) {
        super(properties);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        BlockHitResult hit = raycast(level, player);
        if (hit.getType() != HitResult.Type.BLOCK) return InteractionResultHolder.pass(stack);
        BlockPos pos = hit.getBlockPos();
        BlockState state = level.getBlockState(pos);
        if (!level.mayInteract(player, pos) || !(state.getBlock() instanceof NitrogenBlock nitrogen) || !state.getFluidState().isSource()) {
            return InteractionResultHolder.pass(stack);
        }
        ItemStack filled;
        NitrogenBlock.INSULATED.set(true);
        try {
            filled = nitrogen.pickupBlock(player, level, pos, state);
        } finally {
            NitrogenBlock.INSULATED.set(false);
        }
        if (filled.isEmpty()) return InteractionResultHolder.fail(stack);
        player.awardStat(Stats.ITEM_USED.get(this));
        level.playSound(player, pos, SoundEvents.BUCKET_FILL_POWDER_SNOW, SoundSource.BLOCKS, 1.0f, 0.8f);
        level.gameEvent(player, GameEvent.FLUID_PICKUP, pos);
        ItemStack result = ItemUtils.createFilledResult(stack, player, new ItemStack(UnderfrostItems.NITROGEN_BUCKET.get()));
        return InteractionResultHolder.sidedSuccess(result, level.isClientSide());
    }

    static BlockHitResult raycast(Level level, Player player) {
        Vec3 eye = player.getEyePosition();
        Vec3 end = eye.add(player.getViewVector(1.0f).scale(player.blockInteractionRange()));
        return level.clip(new ClipContext(eye, end, ClipContext.Block.OUTLINE, ClipContext.Fluid.SOURCE_ONLY, player));
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, List<Component> lines, TooltipFlag flag) {
        lines.add(Component.translatable("item.frostescalation.insulated_bucket.tooltip").withStyle(ChatFormatting.GRAY));
    }
}
