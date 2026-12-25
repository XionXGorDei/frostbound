package dev.frostbound.escalation.underfrost.item;

import java.util.List;

import dev.frostbound.escalation.underfrost.UnderfrostItems;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BucketItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.material.Fluid;

/** A full insulated bucket: pours like any bucket and gives the insulated bucket back, not a plain one. */
public class NitrogenBucketItem extends BucketItem {
    public NitrogenBucketItem(Fluid fluid, Properties properties) {
        super(fluid, properties);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        InteractionResultHolder<ItemStack> result = super.use(level, player, hand);
        if (result.getObject().is(Items.BUCKET)) {
            return new InteractionResultHolder<>(result.getResult(), new ItemStack(UnderfrostItems.INSULATED_BUCKET.get()));
        }
        return result;
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, List<Component> lines, TooltipFlag flag) {
        lines.add(Component.translatable("item.frostescalation.liquid_nitrogen_bucket.tooltip").withStyle(ChatFormatting.GRAY));
    }
}
