package dev.frostbound.escalation.villager;

import java.util.List;
import java.util.Optional;

import org.jetbrains.annotations.Nullable;

import com.mojang.datafixers.util.Pair;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.ruin.RuinLocator;
import dev.frostbound.escalation.ruin.RuinStructure;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.HolderSet;
import net.minecraft.core.Registry;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.npc.VillagerTrades.ItemListing;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.MapItem;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.saveddata.maps.MapDecorationType;
import net.minecraft.world.level.saveddata.maps.MapDecorationTypes;
import net.minecraft.world.level.saveddata.maps.MapItemSavedData;

/**
 * Maps to our structures sold by cartographers and the wandering trader. The search runs on the server thread when the
 * offer is made (a villager reaches the level, a trader is first opened), so it is bounded: ruins go through the
 * band-aware RuinLocator, settlements through the vanilla grid search with a small ring count (config). A map whose
 * target is not in range gives no offer and the trade falls back to the next listing of its FirstOf chain.
 */
final class StructureMaps {
    private StructureMaps() {}

    enum Kind {
        RUINS("item.frostescalation.old_map", MapDecorationTypes.RED_X),
        BOILER_HOUSE("item.frostescalation.boiler_map", MapDecorationTypes.RED_X),
        DEEP_RUINS("item.frostescalation.deep_ruin_map", MapDecorationTypes.RED_X),
        DEAD_VILLAGE("item.frostescalation.dead_village_map", MapDecorationTypes.SNOWY_VILLAGE),
        FORT("item.frostescalation.fort_map", MapDecorationTypes.RED_X),
        MANOR("item.frostescalation.manor_map", MapDecorationTypes.WOODLAND_MANSION);

        final String name;
        final Holder<MapDecorationType> decoration;

        Kind(String name, Holder<MapDecorationType> decoration) {
            this.name = name;
            this.decoration = decoration;
        }
    }

    private static final TagKey<Structure> ON_OLD_MAPS = TagKey.create(Registries.STRUCTURE, FrostEscalation.id("on_old_maps"));
    private static final TagKey<Structure> BOILER_HOUSES = TagKey.create(Registries.STRUCTURE, FrostEscalation.id("boiler_houses"));
    private static final TagKey<Structure> DEAD_VILLAGES = TagKey.create(Registries.STRUCTURE, FrostEscalation.id("dead_villages"));
    private static final ResourceKey<Structure> FORT = ResourceKey.create(Registries.STRUCTURE, ResourceLocation.withDefaultNamespace("pillager_outpost"));
    private static final ResourceKey<Structure> MANOR = ResourceKey.create(Registries.STRUCTURE, ResourceLocation.withDefaultNamespace("mansion"));

    /** A map for emeralds (and a compass, like the vanilla explorer maps). */
    record MapListing(Kind kind, int emeralds, boolean compass, int maxUses, int xp) implements ItemListing {
        @Nullable
        @Override
        public MerchantOffer getOffer(Entity trader, RandomSource random) {
            if (!(trader.level() instanceof ServerLevel level) || level.dimension() != Level.OVERWORLD) return null;
            BlockPos target = locate(level, kind, trader.blockPosition(), true);
            if (target == null) return null;
            ItemStack map = MapItem.create(level, target.getX(), target.getZ(), (byte) 2, true, true);
            MapItem.renderBiomePreviewMap(level, map);
            MapItemSavedData.addTargetDecoration(map, target, "+", kind.decoration);
            map.set(DataComponents.ITEM_NAME, Component.translatable(kind.name));
            return new MerchantOffer(new ItemCost(Items.EMERALD, emeralds), compass ? Optional.of(new ItemCost(Items.COMPASS)) : Optional.empty(),
                    map, maxUses, xp, 0.2F);
        }
    }

    /**
     * Nearest target of the kind around a position, or null when there is none within the configured rings. With
     * reserve the target is taken: no later map points to it (and ruins already found by a player are skipped).
     */
    @Nullable
    static BlockPos locate(ServerLevel level, Kind kind, BlockPos from, boolean reserve) {
        return locate(level, kind, from, reserve, kind.ordinal() <= Kind.DEEP_RUINS.ordinal() ? VillagersConfig.ruinRings() : VillagersConfig.settlementRings());
    }

    /** The same with an explicit ring count (for /frost villagers mapbench). */
    @Nullable
    static BlockPos locate(ServerLevel level, Kind kind, BlockPos from, boolean reserve, int rings) {
        long start = System.nanoTime();
        BlockPos found = switch (kind) {
            case RUINS -> ruin(level, tag(level, ON_OLD_MAPS), from, reserve, rings);
            case BOILER_HOUSE -> ruin(level, tag(level, BOILER_HOUSES), from, reserve, rings);
            case DEEP_RUINS -> ruin(level, deepRuins(level), from, reserve, rings);
            case DEAD_VILLAGE -> settlement(level, tag(level, DEAD_VILLAGES), from, reserve, rings);
            case FORT -> settlement(level, single(level, FORT), from, reserve, rings);
            case MANOR -> settlement(level, single(level, MANOR), from, reserve, rings);
        };
        long ms = (System.nanoTime() - start) / 1_000_000;
        if (ms >= VillagersConfig.slowSearchMs()) {
            FrostEscalation.LOGGER.info("winter trades: map search {} ({} rings) from {} took {} ms ({})", kind, rings, from.toShortString(), ms,
                    found == null ? "nothing in range" : "found " + found.toShortString());
        }
        return found;
    }

    @Nullable
    private static BlockPos ruin(ServerLevel level, @Nullable HolderSet<Structure> targets, BlockPos from, boolean reserve, int rings) {
        if (targets == null || targets.size() == 0) return null;
        RuinLocator.Hit hit = RuinLocator.find(level, targets, from, rings, reserve);
        return hit == null ? null : hit.centre();
    }

    @Nullable
    private static BlockPos settlement(ServerLevel level, @Nullable HolderSet<Structure> targets, BlockPos from, boolean reserve, int rings) {
        if (targets == null || targets.size() == 0) return null;
        Pair<BlockPos, Holder<Structure>> hit = level.getChunkSource().getGenerator()
                .findNearestMapStructure(level, targets, from, rings, reserve);
        return hit == null ? null : hit.getFirst();
    }

    @Nullable
    private static HolderSet<Structure> tag(ServerLevel level, TagKey<Structure> tag) {
        return level.registryAccess().registryOrThrow(Registries.STRUCTURE).getTag(tag).orElse(null);
    }

    @Nullable
    private static HolderSet<Structure> single(ServerLevel level, ResourceKey<Structure> key) {
        return level.registryAccess().registryOrThrow(Registries.STRUCTURE).getHolder(key).<HolderSet<Structure>>map(HolderSet::direct).orElse(null);
    }

    /** The ruins of the far band (tier 3): factories, icebreakers, derricks and the rest of the eternal frost. */
    private static HolderSet<Structure> deepRuins(ServerLevel level) {
        Registry<Structure> registry = level.registryAccess().registryOrThrow(Registries.STRUCTURE);
        List<Holder<Structure>> deep = registry.holders()
                .filter(h -> h.value() instanceof RuinStructure ruin && ruin.tier() >= 3)
                .<Holder<Structure>>map(h -> h)
                .toList();
        return HolderSet.direct(deep);
    }
}
