package dev.frostbound.escalation.underfrost.item;

import java.util.List;
import java.util.Optional;

import dev.frostbound.escalation.underfrost.UnderfrostBlocks;
import dev.frostbound.escalation.underfrost.portal.CryoPortalShape;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.gameevent.GameEvent;

/** Cryo igniter: lights a cryo frame into an Underfrost portal. Click the inside of the frame or the frame itself. */
public class CryoIgniterItem extends Item {
    public CryoIgniterItem(Properties properties) {
        super(properties);
    }

    @Override
    public InteractionResult useOn(UseOnContext context) {
        Level level = context.getLevel();
        BlockPos clicked = context.getClickedPos();
        BlockPos inside = clicked.relative(context.getClickedFace());
        Direction.Axis preferred = context.getHorizontalDirection().getClockWise().getAxis();
        // Inside the frame next to the clicked face; or right above a clicked bottom frame block, so a click on its
        // outer side works too.
        Optional<CryoPortalShape> shape = CryoPortalShape.findEmpty(level, inside, preferred);
        if (shape.isEmpty() && level.getBlockState(clicked).is(UnderfrostBlocks.CRYO_FRAME.get())) {
            shape = CryoPortalShape.findEmpty(level, clicked.above(), preferred);
        }
        Player player = context.getPlayer();
        if (shape.isEmpty()) {
            if (player != null && !level.isClientSide) {
                player.displayClientMessage(Component.translatable("message.frostescalation.igniter_no_frame").withStyle(ChatFormatting.GRAY), true);
            }
            level.playSound(player, clicked, SoundEvents.FLINTANDSTEEL_USE, SoundSource.BLOCKS, 0.6f, 1.8f);
            return InteractionResult.sidedSuccess(level.isClientSide);
        }
        if (!level.isClientSide) {
            CryoPortalShape portal = shape.get();
            portal.createPortalBlocks();
            BlockPos center = portal.center();
            level.playSound(null, center, SoundEvents.AMETHYST_CLUSTER_BREAK, SoundSource.BLOCKS, 1.2f, 0.6f);
            level.playSound(null, center, SoundEvents.BEACON_ACTIVATE, SoundSource.BLOCKS, 1.0f, 1.6f);
            if (level instanceof ServerLevel server) {
                server.sendParticles(ParticleTypes.SNOWFLAKE, center.getX() + 0.5, center.getY() + 0.5, center.getZ() + 0.5,
                        40 + portal.area() * 4, 1.0, 1.5, 1.0, 0.08);
                server.sendParticles(ParticleTypes.END_ROD, center.getX() + 0.5, center.getY() + 0.5, center.getZ() + 0.5,
                        12, 0.8, 1.2, 0.8, 0.04);
            }
            level.gameEvent(player, GameEvent.BLOCK_PLACE, center);
            if (player != null) {
                context.getItemInHand().hurtAndBreak(1, player, LivingEntity.getSlotForHand(context.getHand()));
            }
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, List<Component> lines, TooltipFlag flag) {
        lines.add(Component.translatable("item.frostescalation.cryo_igniter.tooltip").withStyle(ChatFormatting.GRAY));
    }
}
