package dev.frostbound.escalation.heating;

import java.util.List;

import dev.frostbound.escalation.furnace.Furnaces;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.block.Block;

/** A machine's heart or controller as an item: one line on what it is, and the tier it was taken down at. */
public class MachineHeartItem extends BlockItem {
    public MachineHeartItem(Block block, Properties properties) {
        super(block, properties);
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, List<Component> lines, TooltipFlag flag) {
        Integer tier = stack.get(Furnaces.TIER.get());
        if (tier != null && tier > 1) {
            lines.add(Component.translatable("item.frostescalation.furnace_heart.tier", tier).withStyle(ChatFormatting.GOLD));
        }
        lines.add(Component.translatable(getDescriptionId() + ".tooltip").withStyle(ChatFormatting.GRAY));
    }
}
