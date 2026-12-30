package dev.frostbound.escalation.underfrost;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.underfrost.item.CryoIgniterItem;
import dev.frostbound.escalation.underfrost.item.InsulatedBucketItem;
import dev.frostbound.escalation.underfrost.item.NitrogenBucketItem;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.neoforged.neoforge.common.DeferredSpawnEggItem;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class UnderfrostItems {
    public static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(FrostEscalation.MODID);
    public static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, FrostEscalation.MODID);

    public static final DeferredItem<CryoIgniterItem> CRYO_IGNITER = ITEMS.registerItem("cryo_igniter", CryoIgniterItem::new,
            new Item.Properties().durability(8).rarity(Rarity.UNCOMMON));
    public static final DeferredItem<InsulatedBucketItem> INSULATED_BUCKET = ITEMS.registerItem("insulated_bucket",
            InsulatedBucketItem::new, new Item.Properties().stacksTo(16));
    // Properties built inside the supplier: the remainder item only exists once registration runs.
    public static final DeferredItem<NitrogenBucketItem> NITROGEN_BUCKET = ITEMS.register("liquid_nitrogen_bucket",
            () -> new NitrogenBucketItem(UnderfrostFluids.SOURCE.get(),
                    new Item.Properties().stacksTo(1).craftRemainder(INSULATED_BUCKET.get())));
    /** Only the look of the frost wraith's projectile. */
    public static final DeferredItem<Item> ICE_CHARGE = ITEMS.registerSimpleItem("ice_charge");

    public static final DeferredItem<?> PERMAFROST = ITEMS.registerSimpleBlockItem(UnderfrostBlocks.PERMAFROST);
    public static final DeferredItem<?> FROST_SLATE = ITEMS.registerSimpleBlockItem(UnderfrostBlocks.FROST_SLATE);
    public static final DeferredItem<?> CRYO_QUARTZ_ORE = ITEMS.registerSimpleBlockItem(UnderfrostBlocks.CRYO_QUARTZ_ORE);
    public static final DeferredItem<?> RELIC_ICE = ITEMS.registerSimpleBlockItem(UnderfrostBlocks.RELIC_ICE,
            new Item.Properties().fireResistant().rarity(Rarity.UNCOMMON));
    public static final DeferredItem<?> FROSTLIGHT = ITEMS.registerSimpleBlockItem(UnderfrostBlocks.FROSTLIGHT);
    public static final DeferredItem<?> FROST_CRYSTAL = ITEMS.registerSimpleBlockItem(UnderfrostBlocks.FROST_CRYSTAL);
    public static final DeferredItem<?> FROST_CRYSTAL_CLUSTER = ITEMS.registerSimpleBlockItem(UnderfrostBlocks.FROST_CRYSTAL_CLUSTER);
    public static final DeferredItem<?> FROZEN_BLAZE = ITEMS.registerSimpleBlockItem(UnderfrostBlocks.FROZEN_BLAZE);
    public static final DeferredItem<?> CRYO_FRAME = ITEMS.registerSimpleBlockItem(UnderfrostBlocks.CRYO_FRAME,
            new Item.Properties().rarity(Rarity.UNCOMMON));
    public static final DeferredItem<?> CRYO_GEYSER = ITEMS.registerSimpleBlockItem(UnderfrostBlocks.CRYO_GEYSER);
    public static final DeferredItem<?> ICICLE = ITEMS.registerSimpleBlockItem(UnderfrostBlocks.ICICLE);
    public static final DeferredItem<?> THIN_ICE = ITEMS.registerSimpleBlockItem(UnderfrostBlocks.THIN_ICE);

    public static final DeferredItem<DeferredSpawnEggItem> FROST_SKELETON_EGG = ITEMS.registerItem("frost_skeleton_spawn_egg",
            p -> new DeferredSpawnEggItem(UnderfrostEntities.FROST_SKELETON, 0xC9DCEC, 0x4FB8E8, p));
    public static final DeferredItem<DeferredSpawnEggItem> FROST_WRAITH_EGG = ITEMS.registerItem("frost_wraith_spawn_egg",
            p -> new DeferredSpawnEggItem(UnderfrostEntities.FROST_WRAITH, 0xE6F2FA, 0x7FD8FF, p));

    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> TAB = TABS.register("underfrost", () -> CreativeModeTab.builder()
            .title(Component.translatable("itemGroup.frostescalation.underfrost"))
            .icon(() -> new ItemStack(CRYO_FRAME.get()))
            .displayItems((params, out) -> {
                out.accept(CRYO_FRAME);
                out.accept(CRYO_IGNITER);
                out.accept(INSULATED_BUCKET);
                out.accept(NITROGEN_BUCKET);
                out.accept(PERMAFROST);
                out.accept(FROST_SLATE);
                out.accept(CRYO_QUARTZ_ORE);
                out.accept(RELIC_ICE);
                out.accept(FROSTLIGHT);
                out.accept(FROST_CRYSTAL);
                out.accept(FROST_CRYSTAL_CLUSTER);
                out.accept(FROZEN_BLAZE);
                out.accept(CRYO_GEYSER);
                out.accept(ICICLE);
                out.accept(THIN_ICE);
                out.accept(FROST_SKELETON_EGG);
                out.accept(FROST_WRAITH_EGG);
            })
            .build());

    private UnderfrostItems() {}
}
