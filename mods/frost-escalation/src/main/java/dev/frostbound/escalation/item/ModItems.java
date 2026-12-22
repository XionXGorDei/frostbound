package dev.frostbound.escalation.item;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Rarity;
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

    private ModItems() {}

    public static void addToTabs(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey() == CreativeModeTabs.INGREDIENTS) {
            event.accept(FROST_SHARD);
            event.accept(FROST_CORE);
        }
    }
}
