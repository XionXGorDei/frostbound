package dev.frostbound.escalation.item;

import java.util.List;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.block.ModBlocks;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModItems {
    public static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(FrostEscalation.MODID);

    /** Dropped by elite mobs. Mid-tier crafting ingredient (recipes via KubeJS). */
    public static final DeferredItem<Item> FROST_SHARD = ITEMS.registerSimpleItem("frost_shard",
            new Item.Properties().rarity(Rarity.UNCOMMON));
    /** Reward for surviving a Frost Night. Late-tier crafting ingredient. */
    public static final DeferredItem<Item> FROST_CORE = ITEMS.registerSimpleItem("frost_core",
            new Item.Properties().rarity(Rarity.RARE));

    // Old-world salvage from ruins (loot tables under data/frostescalation/loot_table/ruins).
    public static final DeferredItem<Item> SCRAP_METAL = ITEMS.registerSimpleItem("scrap_metal");
    public static final DeferredItem<Item> RUSTY_GEAR = ITEMS.registerSimpleItem("rusty_gear");
    public static final DeferredItem<Item> COPPER_WIRE = ITEMS.registerSimpleItem("copper_wire");
    public static final DeferredItem<Item> OLD_CIRCUIT = ITEMS.registerSimpleItem("old_circuit",
            new Item.Properties().rarity(Rarity.UNCOMMON));
    public static final DeferredItem<Item> FIREBRICK = ITEMS.registerSimpleItem("firebrick");
    /** The prize of boiler houses; the heart of the future settlement furnace. */
    public static final DeferredItem<Item> THERMAL_ELEMENT = ITEMS.registerItem("thermal_element",
            p -> new Item(p) {
                @Override
                public void appendHoverText(ItemStack stack, TooltipContext context, List<Component> lines, TooltipFlag flag) {
                    lines.add(Component.translatable("item.frostescalation.thermal_element.tooltip").withStyle(ChatFormatting.GRAY));
                }
            }, new Item.Properties().rarity(Rarity.RARE));
    public static final DeferredItem<CrowbarItem> CROWBAR = ITEMS.registerItem("crowbar", CrowbarItem::new, CrowbarItem.properties());

    public static final DeferredItem<?> RUSTY_CASING = ITEMS.registerSimpleBlockItem(ModBlocks.RUSTY_CASING);
    public static final DeferredItem<?> BROKEN_PLATING = ITEMS.registerSimpleBlockItem(ModBlocks.BROKEN_PLATING);
    public static final DeferredItem<?> PIPE_DEBRIS = ITEMS.registerSimpleBlockItem(ModBlocks.PIPE_DEBRIS);
    public static final DeferredItem<?> DEAD_MACHINE = ITEMS.registerSimpleBlockItem(ModBlocks.DEAD_MACHINE);
    public static final DeferredItem<?> RUIN_SAFE = ITEMS.registerSimpleBlockItem(ModBlocks.RUIN_SAFE);

    private ModItems() {}

    public static void addToTabs(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey() == CreativeModeTabs.INGREDIENTS) {
            event.accept(FROST_SHARD);
            event.accept(FROST_CORE);
            event.accept(SCRAP_METAL);
            event.accept(RUSTY_GEAR);
            event.accept(COPPER_WIRE);
            event.accept(OLD_CIRCUIT);
            event.accept(FIREBRICK);
            event.accept(THERMAL_ELEMENT);
        } else if (event.getTabKey() == CreativeModeTabs.TOOLS_AND_UTILITIES) {
            event.accept(CROWBAR);
        } else if (event.getTabKey() == CreativeModeTabs.BUILDING_BLOCKS) {
            event.accept(RUSTY_CASING);
        } else if (event.getTabKey() == CreativeModeTabs.FUNCTIONAL_BLOCKS) {
            event.accept(BROKEN_PLATING);
            event.accept(PIPE_DEBRIS);
            event.accept(DEAD_MACHINE);
            event.accept(RUIN_SAFE);
        }
    }
}
