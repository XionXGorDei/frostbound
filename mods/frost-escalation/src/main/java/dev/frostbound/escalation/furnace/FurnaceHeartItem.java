package dev.frostbound.escalation.furnace;

import java.util.List;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.block.Block;

/** The heart as an item: says what it is for and keeps the tier of a furnace it was taken from. */
public class FurnaceHeartItem extends BlockItem {
    public FurnaceHeartItem(Block block, Properties properties) {
        super(block, properties);
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, List<Component> lines, TooltipFlag flag) {
        Integer tier = stack.get(Furnaces.TIER.get());
        if (tier != null && tier > 1) {
            lines.add(Component.translatable("item.frostescalation.furnace_heart.tier", tier).withStyle(ChatFormatting.GOLD));
        }
        lines.add(Component.translatable("item.frostescalation.furnace_heart.tooltip").withStyle(ChatFormatting.GRAY));
    }
}
