package dev.frostbound.escalation.underfrost;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.underfrost.beast.Beasts;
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

    public static final DeferredItem<DeferredSpawnEggItem> LURKER_EGG = ITEMS.registerItem("lurker_spawn_egg",
            p -> new DeferredSpawnEggItem(Beasts.LURKER, 0x28405A, 0x6FF4FF, p));
    public static final DeferredItem<DeferredSpawnEggItem> NITROGEN_SLIME_EGG = ITEMS.registerItem("nitrogen_slime_spawn_egg",
            p -> new DeferredSpawnEggItem(Beasts.NITROGEN_SLIME, 0x5FC9EC, 0x0D1C2B, p));
    public static final DeferredItem<DeferredSpawnEggItem> FROST_SPIRIT_EGG = ITEMS.registerItem("frost_spirit_spawn_egg",
            p -> new DeferredSpawnEggItem(Beasts.FROST_SPIRIT, 0x8FB0DC, 0x59F0FF, p));
    public static final DeferredItem<DeferredSpawnEggItem> EXILE_EGG = ITEMS.registerItem("exile_spawn_egg",
            p -> new DeferredSpawnEggItem(Beasts.EXILE, 0xD9D3C6, 0xC08A84, p));
    public static final DeferredItem<DeferredSpawnEggItem> NITROGEN_STRIDER_EGG = ITEMS.registerItem("nitrogen_strider_spawn_egg",
            p -> new DeferredSpawnEggItem(Beasts.NITROGEN_STRIDER, 0x9FB4C8, 0x59ECFF, p));
    public static final DeferredItem<DeferredSpawnEggItem> CRYO_MITE_EGG = ITEMS.registerItem("cryo_mite_spawn_egg",
            p -> new DeferredSpawnEggItem(Beasts.CRYO_MITE, 0x6A5CC0, 0xB6A4FF, p));
    public static final DeferredItem<DeferredSpawnEggItem> CHAINED_BLAZE_EGG = ITEMS.registerItem("chained_blaze_spawn_egg",
            p -> new DeferredSpawnEggItem(Beasts.CHAINED_BLAZE, 0xA9DCF5, 0xFF9A2E, p));
    public static final DeferredItem<DeferredSpawnEggItem> OLD_KEEPER_EGG = ITEMS.registerItem("old_keeper_spawn_egg",
            p -> new DeferredSpawnEggItem(Beasts.OLD_KEEPER, 0xB87333, 0x5FF0FF, p));
    public static final DeferredItem<DeferredSpawnEggItem> WINTER_HEART_EGG = ITEMS.registerItem("winter_heart_spawn_egg",
            p -> new DeferredSpawnEggItem(Beasts.WINTER_HEART, 0x5FB7E8, 0xFFFFFF, p));
    public static final DeferredItem<DeferredSpawnEggItem> HEART_GOLEM_EGG = ITEMS.registerItem("heart_golem_spawn_egg",
            p -> new DeferredSpawnEggItem(Beasts.HEART_GOLEM, 0x8DB4E2, 0xD7FBFF, p));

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
                out.accept(LURKER_EGG);
                out.accept(NITROGEN_SLIME_EGG);
                out.accept(FROST_SPIRIT_EGG);
                out.accept(EXILE_EGG);
                out.accept(NITROGEN_STRIDER_EGG);
                out.accept(CRYO_MITE_EGG);
                out.accept(CHAINED_BLAZE_EGG);
                out.accept(OLD_KEEPER_EGG);
                out.accept(WINTER_HEART_EGG);
                out.accept(HEART_GOLEM_EGG);
            })
            .build());

    private UnderfrostItems() {}
}
