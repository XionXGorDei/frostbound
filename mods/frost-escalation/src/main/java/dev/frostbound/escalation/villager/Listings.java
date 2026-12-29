package dev.frostbound.escalation.villager;

import java.util.Optional;

import org.jetbrains.annotations.Nullable;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.tags.TagKey;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtOps;
import net.minecraft.nbt.TagParser;
import net.minecraft.resources.RegistryOps;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.npc.VillagerTrades.ItemListing;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;

/**
 * Trades of the winter tables. Items are looked up by id when the tables are built, so a trade whose item is missing
 * (KubeJS parts, Cold Sweat, Farmer's Delight ... not installed) is left out instead of crashing.
 */
final class Listings {
    private Listings() {}

    @Nullable
    static Item item(String id) {
        ResourceLocation key = ResourceLocation.tryParse(id);
        if (key == null || !BuiltInRegistries.ITEM.containsKey(key)) {
            FrostEscalation.LOGGER.debug("winter trades: no item {}, trade left out", id);
            return null;
        }
        return BuiltInRegistries.ITEM.get(key);
    }

    /** An item stack with data components, written as SNBT: {id:"...", count:1, components:{...}}. */
    @Nullable
    static ItemStack stack(RegistryAccess access, String snbt) {
        try {
            CompoundTag tag = TagParser.parseTag(snbt);
            if (item(tag.getString("id")) == null) return null;
            return ItemStack.CODEC.parse(RegistryOps.create(NbtOps.INSTANCE, access), tag).result().orElse(null);
        } catch (Exception e) {
            FrostEscalation.LOGGER.warn("winter trades: bad item {}: {}", snbt, e.getMessage());
            return null;
        }
    }

    /** The villager sells: emeralds (and maybe a second cost) for goods. */
    record Sell(ItemStack result, int emeralds, @Nullable ItemCost extra, int maxUses, int xp, float priceMultiplier) implements ItemListing {
        @Override
        public MerchantOffer getOffer(Entity trader, RandomSource random) {
            return new MerchantOffer(new ItemCost(Items.EMERALD, emeralds), Optional.ofNullable(extra), result.copy(), maxUses, xp, priceMultiplier);
        }
    }

    /** The villager buys: goods for emeralds. */
    record Buy(Item item, int count, int emeralds, int maxUses, int xp, float priceMultiplier) implements ItemListing {
        @Override
        public MerchantOffer getOffer(Entity trader, RandomSource random) {
            return new MerchantOffer(new ItemCost(item, count), new ItemStack(Items.EMERALD, emeralds), maxUses, xp, priceMultiplier);
        }
    }

    /**
     * Another mod's trade that may not sell what the pack keeps behind a tier (VillagersConfig neverSell). A villager
     * whose pick gives no offer simply picks another listing of the same level.
     */
    record Guarded(ItemListing inner) implements ItemListing {
        @Nullable
        @Override
        public MerchantOffer getOffer(Entity trader, RandomSource random) {
            MerchantOffer offer = inner.getOffer(trader, random);
            return offer == null || banned(offer.getResult()) ? null : offer;
        }
    }

    static boolean banned(ItemStack stack) {
        String id = BuiltInRegistries.ITEM.getKey(stack.getItem()).toString();
        for (String entry : VillagersConfig.neverSell()) {
            if (entry.startsWith("#")) {
                ResourceLocation tag = ResourceLocation.tryParse(entry.substring(1));
                if (tag != null && stack.is(TagKey.create(Registries.ITEM, tag))) return true;
            } else if (entry.equals(id)) {
                return true;
            }
        }
        return false;
    }
}
