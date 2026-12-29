package dev.frostbound.escalation.furnace;

import java.util.ArrayList;
import java.util.List;

import javax.annotation.Nullable;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

/** Items an upgrade takes from the player's inventory, written in the config as "id", "id*n" or "#tag*n". */
public record UpgradeCost(@Nullable Item item, @Nullable TagKey<Item> tag, int count) {
    /** Cost of going from {@code tier} to the next one; empty list = no further tier. */
    public static List<UpgradeCost> forTier(int tier) {
        if (tier >= 3) return List.of();
        return of((tier == 1 ? FurnaceConfig.UPGRADE_T2 : FurnaceConfig.UPGRADE_T3).get());
    }

    /** Costs written in a config list; entries that do not parse are left out. */
    public static List<UpgradeCost> of(List<? extends String> entries) {
        List<UpgradeCost> list = new ArrayList<>();
        for (String s : entries) {
            UpgradeCost cost = parse(s);
            if (cost != null) list.add(cost);
        }
        return list;
    }

    @Nullable
    static UpgradeCost parse(String text) {
        String s = text.trim();
        int count = 1;
        int star = s.lastIndexOf('*');
        if (star > 0) {
            try {
                count = Integer.parseInt(s.substring(star + 1).trim());
            } catch (NumberFormatException e) {
                return null;
            }
            s = s.substring(0, star).trim();
        }
        if (s.startsWith("#")) {
            ResourceLocation id = ResourceLocation.tryParse(s.substring(1));
            return id == null ? null : new UpgradeCost(null, TagKey.create(Registries.ITEM, id), count);
        }
        ResourceLocation id = ResourceLocation.tryParse(s);
        if (id == null || !BuiltInRegistries.ITEM.containsKey(id)) return null;
        return new UpgradeCost(BuiltInRegistries.ITEM.get(id), null, count);
    }

    public boolean matches(ItemStack stack) {
        if (stack.isEmpty()) return false;
        return item != null ? stack.is(item) : stack.is(tag);
    }

    /** How many matching items the player carries. */
    public int available(Player player) {
        int n = 0;
        Inventory inv = player.getInventory();
        for (int i = 0; i < inv.getContainerSize(); i++) {
            ItemStack stack = inv.getItem(i);
            if (matches(stack)) n += stack.getCount();
        }
        return n;
    }

    /** An item to show for it (the first of a tag), for the tooltip of the upgrade button. */
    public ItemStack icon() {
        if (item != null) return new ItemStack(item, count);
        for (var holder : BuiltInRegistries.ITEM.getTagOrEmpty(tag)) return new ItemStack(holder.value(), count);
        return new ItemStack(Items.BARRIER);
    }

    public Component name() {
        ItemStack icon = icon();
        return icon.is(Items.BARRIER) ? Component.literal("#" + tag.location()) : icon.getHoverName();
    }

    public static boolean canPay(Player player, List<UpgradeCost> costs) {
        if (player.isCreative()) return true;
        for (UpgradeCost c : costs) {
            if (c.available(player) < c.count) return false;
        }
        return !costs.isEmpty();
    }

    public static void pay(Player player, List<UpgradeCost> costs) {
        if (player.isCreative()) return;
        Inventory inv = player.getInventory();
        for (UpgradeCost c : costs) {
            int left = c.count;
            for (int i = 0; i < inv.getContainerSize() && left > 0; i++) {
                ItemStack stack = inv.getItem(i);
                if (!c.matches(stack)) continue;
                int take = Math.min(left, stack.getCount());
                stack.shrink(take);
                left -= take;
            }
        }
        inv.setChanged();
    }
}
