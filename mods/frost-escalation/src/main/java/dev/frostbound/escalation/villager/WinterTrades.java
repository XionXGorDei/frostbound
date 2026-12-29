package dev.frostbound.escalation.villager;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import org.jetbrains.annotations.Nullable;

import dev.frostbound.escalation.FrostEscalation;
import it.unimi.dsi.fastutil.ints.Int2ObjectMap;
import it.unimi.dsi.fastutil.ints.Int2ObjectOpenHashMap;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.EnchantmentTags;
import net.minecraft.world.entity.npc.VillagerProfession;
import net.minecraft.world.entity.npc.VillagerTrades;
import net.minecraft.world.entity.npc.VillagerTrades.ItemListing;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.ItemCost;

/**
 * The trades of the winter: every vanilla profession and the wandering trader get new tables, the professions of
 * Immersive Engineering, AE2 and Ice and Fire keep theirs and get winter trades on top.
 * <p>
 * Applied as the last step of a data load (TagsUpdatedEvent at the lowest priority), after NeoForge has posted the
 * trade events and every mod (Moonlight data trades, Farmer's Delight ...) has added to them, so the result does not
 * depend on the order of the mods.
 * <p>
 * Rules of the tables (docs/frost-escalation.md 1.17): no frost cores, no Underfrost goods, no boards and control units,
 * nothing that skips a tier; whatever a villager sells cannot be crafted into something a villager buys for more.
 */
public final class WinterTrades {
    private WinterTrades() {}

    static final float LOW = 0.05F;
    static final float HIGH = 0.2F;

    /**
     * Rewrites VillagerTrades.TRADES and WANDERING_TRADER_TRADES. Called after every server data load. Trades of other
     * mods that stay are wrapped in Listings.Guarded, so none of them sells a good of the neverSell list.
     */
    static void apply(RegistryAccess access) {
        if (!VillagersConfig.winterTrades()) return;
        int replaced = 0, added = 0, guarded = 0;
        Map<ResourceLocation, Table> tables = tables(access);
        for (VillagerProfession profession : BuiltInRegistries.VILLAGER_PROFESSION) {
            Table table = tables.get(BuiltInRegistries.VILLAGER_PROFESSION.getKey(profession));
            Int2ObjectMap<ItemListing[]> old = VillagerTrades.TRADES.get(profession);
            if (table == null && old == null) continue;
            Int2ObjectMap<ItemListing[]> result = new Int2ObjectOpenHashMap<>();
            for (int level = 1; level <= 5; level++) {
                List<ItemListing> list = new ArrayList<>();
                if ((table == null || !table.replace) && old != null && old.get(level) != null) {
                    for (ItemListing listing : old.get(level)) {
                        list.add(listing instanceof Listings.Guarded ? listing : new Listings.Guarded(listing));
                        guarded++;
                    }
                }
                if (table != null) list.addAll(table.level(level));
                result.put(level, list.toArray(new ItemListing[0]));
            }
            VillagerTrades.TRADES.put(profession, result);
            if (table != null && table.replace) replaced++;
            else if (table != null) added++;
        }
        Table wanderer = wanderer(access);
        VillagerTrades.WANDERING_TRADER_TRADES.put(1, wanderer.level(1).toArray(new ItemListing[0]));
        VillagerTrades.WANDERING_TRADER_TRADES.put(2, wanderer.level(2).toArray(new ItemListing[0]));
        FrostEscalation.LOGGER.info("winter trades: {} professions with winter tables, {} with winter trades added, {} trades of other mods "
                + "guarded, wandering trader {}+{}", replaced, added, guarded, wanderer.level(1).size(), wanderer.level(2).size());
    }

    /** Trade table of one profession, level by level. */
    static final class Table {
        final boolean replace;
        private final RegistryAccess access;
        private final Int2ObjectMap<List<ItemListing>> levels = new Int2ObjectOpenHashMap<>();
        private int level = 1;

        Table(RegistryAccess access, boolean replace) {
            this.access = access;
            this.replace = replace;
        }

        List<ItemListing> level(int l) {
            return levels.getOrDefault(l, List.of());
        }

        Table at(int l) {
            level = l;
            return this;
        }

        Table add(@Nullable ItemListing listing) {
            if (listing != null) levels.computeIfAbsent(level, k -> new ArrayList<>()).add(listing);
            return this;
        }

        /** Sells count items for emeralds. */
        Table sell(String id, int count, int emeralds, int maxUses, int xp) {
            return sell(id, count, emeralds, maxUses, xp, LOW);
        }

        Table sell(String id, int count, int emeralds, int maxUses, int xp, float mult) {
            Item item = Listings.item(id);
            return item == null ? this : add(new Listings.Sell(new ItemStack(item, count), emeralds, null, maxUses, xp, mult));
        }

        /** Sells an item stack with components (SNBT). */
        Table sellStack(String snbt, int emeralds, int maxUses, int xp) {
            ItemStack stack = Listings.stack(access, snbt);
            return stack == null ? this : add(new Listings.Sell(stack, emeralds, null, maxUses, xp, LOW));
        }

        /** Sells count items for emeralds plus costCount of another item (raw fish to cook, a part to finish ...). */
        Table barter(String costId, int costCount, int emeralds, String id, int count, int maxUses, int xp) {
            Item cost = Listings.item(costId), item = Listings.item(id);
            if (cost == null || item == null) return this;
            return add(new Listings.Sell(new ItemStack(item, count), emeralds, new ItemCost(cost, costCount), maxUses, xp, LOW));
        }

        /** Buys count items for one emerald. */
        Table buy(String id, int count, int maxUses, int xp) {
            return buyFor(id, count, 1, maxUses, xp);
        }

        /** Buys count items for several emeralds. */
        Table buyFor(String id, int count, int emeralds, int maxUses, int xp) {
            Item item = Listings.item(id);
            return item == null ? this : add(new Listings.Buy(item, count, emeralds, maxUses, xp, LOW));
        }

        /**
         * A map to a structure of the kind for emeralds and a compass. Without one in reach it becomes a map to the nearest
         * old ruin, and without a ruin a map of the surroundings (PendingMaps).
         */
        Table map(StructureMaps.Kind kind, int emeralds, int maxUses, int xp) {
            return add(new StructureMaps.MapListing(kind, emeralds, true, maxUses, xp));
        }

        Table enchanted(Item item, int baseCost, int maxUses, int xp) {
            return add(new VillagerTrades.EnchantedItemForEmeralds(item, baseCost, maxUses, xp, HIGH));
        }

        Table book(int xp) {
            return add(new VillagerTrades.EnchantBookForEmeralds(xp, EnchantmentTags.TRADEABLE));
        }

        Table dyed(Item item, int emeralds, int maxUses, int xp) {
            return add(new VillagerTrades.DyedArmorForEmeralds(item, emeralds, maxUses, xp));
        }
    }

    private static final String HOT_WATERSKIN = "{id:\"cold_sweat:filled_waterskin\",count:1,components:{\"cold_sweat:temperature\":50.0d}}";
    private static final String SLOWNESS_ARROWS = "{id:\"minecraft:tipped_arrow\",count:5,components:{\"minecraft:potion_contents\":{potion:\"minecraft:slowness\"}}}";

    private static ResourceLocation mc(String path) {
        return ResourceLocation.withDefaultNamespace(path);
    }

    /** Every table by profession id, built fresh on each data load (so missing items are checked again). */
    static Map<ResourceLocation, Table> tables(RegistryAccess access) {
        Map<ResourceLocation, Table> t = new LinkedHashMap<>();

        // Armourer and boiler man: iron armour, warm devices of Cold Sweat, fuel and scrap. No thermal element: it stays loot
        // of the boiler houses and the farthest ruins.
        t.put(mc("armorer"), new Table(access, true)
                .at(1).buy("minecraft:coal", 15, 16, 2).buy("frostescalation:scrap_metal", 16, 16, 2)
                .sell("minecraft:iron_helmet", 1, 5, 12, 1, HIGH).sell("minecraft:iron_boots", 1, 4, 12, 1, HIGH)
                .sell("cold_sweat:smokestack", 1, 2, 12, 1)
                .at(2).buy("minecraft:iron_ingot", 4, 12, 10).sell("minecraft:iron_leggings", 1, 7, 12, 5, HIGH)
                .sell("minecraft:iron_chestplate", 1, 9, 12, 5, HIGH).sell("cold_sweat:boiler", 1, 6, 6, 5)
                .at(3).buy("immersiveengineering:coal_coke", 10, 16, 20).buy("minecraft:lava_bucket", 1, 12, 20)
                .sell("minecraft:shield", 1, 5, 12, 10, HIGH).sell("cold_sweat:hearth", 1, 12, 4, 10)
                .at(4).buy("minecraft:diamond", 1, 12, 30).enchanted(Items.DIAMOND_LEGGINGS, 14, 3, 15).enchanted(Items.DIAMOND_BOOTS, 8, 3, 15)
                .at(5).enchanted(Items.DIAMOND_HELMET, 8, 3, 30).enchanted(Items.DIAMOND_CHESTPLATE, 16, 3, 30));

        // Butcher: buys game and berries, sells cooked meat, pemmican for the road and hot stews.
        t.put(mc("butcher"), new Table(access, true)
                .at(1).buy("minecraft:chicken", 14, 16, 2).buy("minecraft:porkchop", 7, 16, 2).buy("minecraft:rabbit", 4, 16, 2)
                .sell("frostbound:pemmican", 3, 2, 12, 1)
                .at(2).buy("minecraft:coal", 15, 16, 10).sell("minecraft:cooked_porkchop", 5, 1, 16, 5)
                .sell("minecraft:cooked_chicken", 8, 1, 16, 5).sell("minecraft:rabbit_stew", 1, 1, 12, 5)
                .at(3).buy("minecraft:mutton", 7, 16, 20).buy("minecraft:beef", 10, 16, 20)
                .sell("farmersdelight:beef_stew", 1, 2, 12, 10).sellStack(HOT_WATERSKIN, 2, 8, 10)
                .at(4).buy("minecraft:dried_kelp_block", 10, 12, 30).sell("farmersdelight:chicken_soup", 1, 2, 12, 15)
                .sell("farmersdelight:bone_broth", 1, 1, 12, 15)
                .at(5).buy("minecraft:sweet_berries", 10, 12, 30).sell("frostbound:pemmican", 8, 4, 12, 30)
                .sell("farmersdelight:shepherds_pie_block", 1, 4, 6, 30));

        // Cartographer: maps to the ruins of the old world, boiler houses, dead villages, forts and manors.
        // The maps of levels 2 and 3 have two listings each, so both always show up.
        t.put(mc("cartographer"), new Table(access, true)
                .at(1).buy("minecraft:paper", 24, 16, 2).sell("minecraft:map", 1, 4, 12, 1).buy("minecraft:glass_pane", 11, 16, 2)
                .at(2).map(StructureMaps.Kind.RUINS, 7, 3, 5).map(StructureMaps.Kind.DEAD_VILLAGE, 9, 3, 5)
                .at(3).map(StructureMaps.Kind.BOILER_HOUSE, 12, 2, 10).map(StructureMaps.Kind.FORT, 12, 2, 10)
                .at(4).map(StructureMaps.Kind.DEEP_RUINS, 18, 2, 15).sell("cold_sweat:thermometer", 1, 4, 6, 15)
                .sell("minecraft:spyglass", 1, 5, 6, 15).buy("minecraft:compass", 1, 12, 15)
                .at(5).map(StructureMaps.Kind.MANOR, 20, 1, 30).sell("supplementaries:globe", 1, 8, 4, 30)
                .sell("minecraft:globe_banner_pattern", 1, 8, 12, 30));

        // Cleric and healer: buys what the dead and the escalating mobs leave behind, sells warmth and the vanilla goods
        // that skip nothing (no glowstone: it comes from the Underfrost now).
        t.put(mc("cleric"), new Table(access, true)
                .at(1).buy("minecraft:rotten_flesh", 32, 16, 2).buy("minecraft:bone", 16, 16, 2).sell("minecraft:redstone", 2, 1, 12, 1)
                .at(2).buy("minecraft:gold_ingot", 3, 12, 10).sell("minecraft:lapis_lazuli", 1, 1, 12, 5)
                .sell("farmersdelight:hot_cocoa", 1, 1, 12, 5)
                .at(3).buy("minecraft:rabbit_foot", 2, 12, 20).buy("minecraft:glass_bottle", 9, 12, 20).sellStack(HOT_WATERSKIN, 2, 8, 10)
                .at(4).buyFor("frostescalation:frost_shard", 1, 3, 8, 30).buy("minecraft:nether_wart", 22, 12, 30)
                .sell("minecraft:ender_pearl", 1, 5, 12, 15)
                .at(5).sell("minecraft:experience_bottle", 1, 3, 12, 30).sell("minecraft:golden_carrot", 3, 3, 12, 30));

        // Farmer of the greenhouses: buys the crops, sells bread, pies and soups.
        t.put(mc("farmer"), new Table(access, true)
                .at(1).buy("minecraft:wheat", 20, 16, 2).buy("minecraft:potato", 26, 16, 2).buy("minecraft:carrot", 22, 16, 2)
                .buy("minecraft:beetroot", 15, 16, 2).sell("minecraft:bread", 6, 1, 16, 1)
                .at(2).buy("minecraft:pumpkin", 6, 12, 10).sell("minecraft:pumpkin_pie", 4, 1, 12, 5)
                .sell("minecraft:baked_potato", 6, 1, 16, 5).sell("farmersdelight:vegetable_soup", 1, 1, 12, 5)
                .at(3).buy("minecraft:melon", 4, 12, 20).buy("farmersdelight:cabbage", 16, 16, 20)
                .sell("minecraft:cookie", 18, 3, 12, 10).sell("farmersdelight:pumpkin_soup", 1, 1, 12, 10)
                .at(4).buy("farmersdelight:onion", 22, 16, 30).sell("minecraft:cake", 1, 1, 12, 15)
                .sell("farmersdelight:stuffed_potato", 2, 1, 12, 15)
                .at(5).sell("minecraft:golden_carrot", 3, 3, 12, 30).sell("minecraft:glistering_melon_slice", 3, 4, 12, 30));

        // Fisherman of the ice holes: buys line and fish, cooks the catch, sells campfires and fish stews.
        t.put(mc("fisherman"), new Table(access, true)
                .at(1).buy("minecraft:string", 20, 16, 2).buy("minecraft:coal", 10, 16, 2)
                .barter("minecraft:cod", 6, 1, "minecraft:cooked_cod", 6, 16, 1).sell("minecraft:campfire", 1, 2, 12, 1)
                .at(2).buy("minecraft:cod", 15, 16, 10).barter("minecraft:salmon", 6, 1, "minecraft:cooked_salmon", 6, 16, 5)
                .sell("minecraft:cod_bucket", 1, 3, 16, 5)
                .at(3).buy("minecraft:salmon", 13, 16, 20).sell("farmersdelight:fish_stew", 1, 2, 12, 10)
                .enchanted(Items.FISHING_ROD, 3, 3, 10)
                .at(4).buy("minecraft:spruce_boat", 1, 12, 30).sell("farmersdelight:baked_cod_stew", 1, 2, 12, 15)
                .sell("minecraft:salmon_bucket", 1, 3, 12, 15)
                .at(5).enchanted(Items.FISHING_ROD, 6, 3, 30).sell("farmersdelight:grilled_salmon", 1, 2, 12, 30));

        // Fletcher and hunter: arrows stay, slowness arrows for the frost.
        t.put(mc("fletcher"), new Table(access, true)
                .at(1).buy("minecraft:stick", 32, 16, 2).sell("minecraft:arrow", 16, 1, 12, 1)
                .barter("minecraft:gravel", 10, 1, "minecraft:flint", 10, 12, 1)
                .at(2).buy("minecraft:flint", 26, 12, 10).sell("minecraft:bow", 1, 2, 12, 5)
                .at(3).buy("minecraft:string", 14, 16, 20).sell("minecraft:crossbow", 1, 3, 12, 10)
                .add(slownessArrows(access))
                .at(4).buy("minecraft:feather", 24, 16, 30).enchanted(Items.BOW, 2, 3, 15)
                .at(5).buy("minecraft:tripwire_hook", 8, 12, 30).enchanted(Items.CROSSBOW, 3, 3, 30));

        // Furrier: leather, goat fur, warm lining and the goat fur clothes of Cold Sweat.
        t.put(mc("leatherworker"), new Table(access, true)
                .at(1).buy("minecraft:leather", 6, 16, 2).sell("cold_sweat:goat_fur", 2, 3, 12, 1)
                .dyed(Items.LEATHER_CHESTPLATE, 5, 12, 1)
                .at(2).buy("minecraft:rabbit_hide", 9, 16, 10).sell("frostbound:lining", 1, 2, 12, 5)
                .dyed(Items.LEATHER_HELMET, 5, 12, 5).dyed(Items.LEATHER_BOOTS, 4, 12, 5)
                .at(3).buy("cold_sweat:goat_fur", 4, 12, 20).sell("cold_sweat:goat_fur_helmet", 1, 6, 12, 10, HIGH)
                .sell("cold_sweat:goat_fur_boots", 1, 6, 12, 10, HIGH)
                .at(4).buy("minecraft:string", 20, 16, 30).sell("cold_sweat:goat_fur_leggings", 1, 9, 12, 15, HIGH)
                .sell("minecraft:saddle", 1, 6, 12, 15, HIGH)
                .at(5).sell("cold_sweat:goat_fur_chestplate", 1, 11, 12, 30, HIGH).sell("sophisticatedbackpacks:backpack", 1, 12, 3, 30));

        // Librarian: the books stay as they are (enchanted books are a big part of the game), with candles for the long night.
        t.put(mc("librarian"), new Table(access, true)
                .at(1).buy("minecraft:paper", 24, 16, 2).book(1).sell("minecraft:bookshelf", 1, 9, 12, 1).sell("minecraft:white_candle", 3, 1, 12, 1)
                .at(2).buy("minecraft:book", 4, 12, 10).book(5).sell("minecraft:lantern", 1, 1, 12, 5)
                .at(3).buy("minecraft:ink_sac", 5, 12, 20).book(10).sell("minecraft:glass", 4, 1, 12, 10)
                .at(4).buy("minecraft:writable_book", 2, 12, 30).book(15).sell("minecraft:clock", 1, 5, 12, 15)
                .sell("minecraft:compass", 1, 4, 12, 15)
                .at(5).sell("minecraft:name_tag", 1, 20, 12, 30));

        // Stove maker: clay and stone in, bricks, fireclay, firebricks, chimneys and heating coils out (no quartz:
        // it comes from the Underfrost now).
        t.put(mc("mason"), new Table(access, true)
                .at(1).buy("minecraft:clay_ball", 10, 16, 2).sell("minecraft:brick", 10, 1, 16, 1).sell("frostbound:fireclay", 4, 1, 12, 1)
                .at(2).buy("minecraft:stone", 20, 16, 10).sell("frostescalation:firebrick", 4, 2, 12, 5)
                .sell("cold_sweat:smokestack", 1, 2, 12, 5).sell("minecraft:chiseled_stone_bricks", 4, 1, 16, 5)
                .at(3).buy("minecraft:granite", 16, 16, 20).buy("minecraft:andesite", 16, 16, 20).buy("minecraft:diorite", 16, 16, 20)
                .sell("minecraft:packed_ice", 4, 2, 12, 10).sell("farmersdelight:stove", 1, 8, 4, 10)
                .at(4).buy("minecraft:quartz", 12, 12, 30).sell("minecraft:terracotta", 2, 1, 12, 15)
                .sell("minecraft:polished_andesite", 4, 1, 16, 15)
                .at(5).sell("frostbound:heating_coil", 1, 8, 3, 30).sell("minecraft:polished_deepslate", 4, 1, 12, 30));

        // Shepherd and felt maker: wool and dyes in, felt, beds, banners and the sewing table out.
        t.put(mc("shepherd"), new Table(access, true)
                .at(1).buy("minecraft:white_wool", 18, 16, 2).buy("minecraft:brown_wool", 18, 16, 2).buy("minecraft:gray_wool", 18, 16, 2)
                .buy("minecraft:black_wool", 18, 16, 2).sell("minecraft:shears", 1, 2, 12, 1)
                .at(2).buy("minecraft:white_dye", 12, 16, 10).buy("minecraft:gray_dye", 12, 16, 10).sell("frostbound:felt", 3, 1, 16, 5)
                .sell("minecraft:white_carpet", 4, 1, 16, 5)
                .at(3).buy("minecraft:brown_dye", 12, 16, 20).buy("minecraft:black_dye", 12, 16, 20).sell("minecraft:white_bed", 1, 3, 12, 10)
                .sell("minecraft:red_bed", 1, 3, 12, 10).sell("cold_sweat:sewing_table", 1, 4, 6, 10)
                .at(4).buy("minecraft:red_dye", 12, 16, 30).buy("minecraft:blue_dye", 12, 16, 30).sell("minecraft:white_banner", 1, 3, 12, 15)
                .sell("minecraft:red_banner", 1, 3, 12, 15)
                .at(5).sell("minecraft:painting", 3, 2, 12, 30).sell("frostbound:felt", 12, 3, 12, 30));

        // Mechanic: scrap and rusty gears in, crowbars, patched plates, cleaned gears and restored mechanisms out.
        t.put(mc("toolsmith"), new Table(access, true)
                .at(1).buy("minecraft:coal", 15, 16, 2).buy("frostescalation:scrap_metal", 16, 16, 2)
                .sell("minecraft:stone_axe", 1, 1, 12, 1, HIGH).sell("frostescalation:crowbar", 1, 4, 6, 1, HIGH)
                .at(2).buy("minecraft:iron_ingot", 4, 12, 10).buy("frostescalation:rusty_gear", 4, 16, 10)
                .sell("frostbound:patched_plate", 2, 3, 12, 5)
                .at(3).buy("minecraft:flint", 30, 12, 20).enchanted(Items.IRON_AXE, 1, 3, 10).enchanted(Items.IRON_SHOVEL, 2, 3, 10)
                .enchanted(Items.IRON_PICKAXE, 3, 3, 10).sell("frostbound:cleaned_gear", 2, 4, 12, 10)
                .at(4).buy("minecraft:diamond", 1, 12, 30).buyFor("frostescalation:old_circuit", 1, 2, 6, 30)
                .enchanted(Items.DIAMOND_AXE, 12, 3, 15).enchanted(Items.DIAMOND_SHOVEL, 5, 3, 15)
                .at(5).enchanted(Items.DIAMOND_PICKAXE, 13, 3, 30).sell("frostbound:restored_mechanism", 1, 10, 3, 30));

        // Weaponsmith: weapons as before, plus crowbars and frost shards bought from the hunters of elites.
        t.put(mc("weaponsmith"), new Table(access, true)
                .at(1).buy("minecraft:coal", 15, 16, 2).sell("minecraft:iron_axe", 1, 3, 12, 1, HIGH).enchanted(Items.IRON_SWORD, 2, 3, 1)
                .at(2).buy("minecraft:iron_ingot", 4, 12, 10).sell("frostescalation:crowbar", 1, 4, 6, 5, HIGH)
                .sell("minecraft:iron_sword", 1, 3, 12, 5, HIGH)
                .at(3).buy("minecraft:flint", 24, 12, 20).buyFor("frostescalation:frost_shard", 1, 3, 8, 20)
                .at(4).buy("minecraft:diamond", 1, 12, 30).enchanted(Items.DIAMOND_AXE, 12, 3, 15)
                .at(5).enchanted(Items.DIAMOND_SWORD, 8, 3, 30));

        modProfessions(access, t);
        return t;
    }

    /** Winter trades on top of the own trades of other mods' professions. */
    private static void modProfessions(RegistryAccess access, Map<ResourceLocation, Table> t) {
        t.put(ResourceLocation.fromNamespaceAndPath("immersiveengineering", "engineer"), new Table(access, false)
                .at(1).buy("frostescalation:scrap_metal", 16, 16, 2)
                .at(2).sell("frostbound:patched_plate", 2, 3, 12, 5)
                .at(3).buy("frostescalation:rusty_gear", 4, 16, 20)
                .at(4).sell("frostbound:cleaned_gear", 2, 4, 12, 15)
                .at(5).sell("frostbound:restored_mechanism", 1, 10, 3, 30));
        t.put(ResourceLocation.fromNamespaceAndPath("immersiveengineering", "machinist"), new Table(access, false)
                .at(1).buy("frostescalation:rusty_gear", 4, 16, 2)
                .at(2).sell("frostescalation:crowbar", 1, 4, 6, 5, HIGH)
                .at(3).buy("frostescalation:scrap_metal", 16, 16, 20)
                .at(4).sell("frostbound:cleaned_gear", 2, 4, 12, 15));
        t.put(ResourceLocation.fromNamespaceAndPath("immersiveengineering", "electrician"), new Table(access, false)
                .at(1).buy("frostescalation:copper_wire", 8, 16, 2)
                .at(2).buyFor("frostescalation:old_circuit", 1, 2, 6, 10)
                .at(3).sell("frostbound:heating_coil", 1, 7, 4, 10)
                .at(4).buy("frostescalation:copper_wire", 6, 16, 30)
                .at(5).buyFor("frostescalation:old_circuit", 2, 5, 6, 30));
        t.put(ResourceLocation.fromNamespaceAndPath("immersiveengineering", "outfitter"), new Table(access, false)
                .at(1).sell("frostbound:felt", 3, 1, 16, 1)
                .at(2).sell("frostbound:lining", 1, 2, 12, 5)
                .at(3).sell("cold_sweat:goat_fur", 2, 3, 12, 10)
                .at(4).sell("cold_sweat:goat_fur_helmet", 1, 6, 12, 15, HIGH));
        t.put(ResourceLocation.fromNamespaceAndPath("immersiveengineering", "gunsmith"), new Table(access, false)
                .at(1).buy("frostescalation:scrap_metal", 16, 16, 2)
                .at(3).buyFor("frostescalation:frost_shard", 1, 3, 8, 20)
                .at(4).add(slownessArrows(access)));
        // Its presses are on the neverSell list (meteorites), so level 4 gets a winter trade instead.
        t.put(ResourceLocation.fromNamespaceAndPath("ae2", "fluix_researcher"), new Table(access, false)
                .at(1).buy("frostescalation:copper_wire", 8, 16, 2)
                .at(2).buyFor("frostescalation:old_circuit", 1, 2, 6, 10)
                .at(3).buyFor("frostescalation:frost_shard", 1, 3, 8, 20)
                .at(4).buyFor("frostescalation:old_circuit", 2, 5, 6, 30));
        t.put(ResourceLocation.fromNamespaceAndPath("iceandfire", "scribe"), new Table(access, false)
                .at(1).buy("minecraft:paper", 24, 16, 2)
                .at(2).map(StructureMaps.Kind.RUINS, 8, 2, 10)
                .at(3).map(StructureMaps.Kind.DEAD_VILLAGE, 10, 2, 20)
                .at(4).map(StructureMaps.Kind.BOILER_HOUSE, 13, 2, 15)
                .at(5).map(StructureMaps.Kind.DEEP_RUINS, 18, 1, 30));
    }

    @Nullable
    private static ItemListing slownessArrows(RegistryAccess access) {
        ItemStack arrows = Listings.stack(access, SLOWNESS_ARROWS);
        Item arrow = Listings.item("minecraft:arrow");
        return arrows == null || arrow == null ? null : new Listings.Sell(arrows, 2, new ItemCost(arrow, 5), 12, 10, LOW);
    }

    /** The wandering trader: a winter pedlar. Five goods from level 1, one rare thing from level 2. */
    static Table wanderer(RegistryAccess access) {
        return new Table(access, true)
                .at(1).sell("frostbound:pemmican", 4, 2, 5, 1).sell("cold_sweat:goat_fur", 3, 4, 4, 1).sell("frostbound:felt", 4, 2, 6, 1)
                .sell("frostbound:lining", 2, 4, 3, 1).sell("minecraft:coal", 16, 2, 6, 1).sell("immersiveengineering:coal_coke", 8, 3, 4, 1)
                .sell("minecraft:campfire", 1, 2, 4, 1).sell("minecraft:packed_ice", 4, 2, 4, 1).sell("minecraft:spruce_sapling", 1, 5, 8, 1)
                .sell("minecraft:birch_sapling", 1, 5, 8, 1).sell("minecraft:sweet_berries", 8, 1, 8, 1).sell("minecraft:glow_berries", 4, 2, 6, 1)
                .sell("farmersdelight:cabbage_seeds", 4, 1, 6, 1).sell("farmersdelight:hot_cocoa", 1, 1, 6, 1)
                .sell("cold_sweat:waterskin", 1, 2, 4, 1).sell("minecraft:lantern", 1, 1, 6, 1)
                .at(2).add(new StructureMaps.MapListing(StructureMaps.Kind.RUINS, 10, false, 1, 1))
                .sell("frostbound:heating_coil", 1, 8, 2, 1).sell("frostescalation:old_circuit", 2, 6, 2, 1)
                .sell("cold_sweat:goat_fur_chestplate", 1, 12, 1, 1).sell("cold_sweat:thermometer", 1, 4, 2, 1)
                .sell("frostescalation:crowbar", 1, 5, 1, 1).sell("frostescalation:firebrick", 8, 4, 2, 1);
    }
}
