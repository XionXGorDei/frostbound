package dev.frostbound.escalation.villager;

import java.util.List;
import java.util.Optional;

import org.jetbrains.annotations.Nullable;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.ruin.RuinData;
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
import net.minecraft.tags.BiomeTags;
import net.minecraft.tags.TagKey;
import net.minecraft.util.Mth;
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
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.saveddata.maps.MapDecorationType;
import net.minecraft.world.level.saveddata.maps.MapDecorationTypes;
import net.minecraft.world.level.saveddata.maps.MapItemSavedData;

/**
 * Maps to our structures sold by cartographers, scribes and the wandering trader.
 * <p>
 * Measured on seed 12345 in unexplored land, a search on the server thread (the vanilla locate) took 0.5 s for ruins and
 * 1.3-3.7 s for dead villages, forts and manors at 3 rings, the vanilla biome preview of the map another 0.4-0.7 s, and
 * generating the chunk of a found target 0.05-0.5 s. So the target is predicted on a background thread (MapSearch,
 * PendingMaps: 0.5-6 s there), no chunk is generated for it, and the preview samples a sixteenth of the biomes: the
 * server thread spends some 20-50 ms per map.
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

    /** A map for emeralds (and a compass, like the vanilla explorer maps). It opens once its target is found. */
    record MapListing(Kind kind, int emeralds, boolean compass, int maxUses, int xp) implements ItemListing {
        @Nullable
        @Override
        public MerchantOffer getOffer(Entity trader, RandomSource random) {
            if (!(trader.level() instanceof ServerLevel level) || level.dimension() != Level.OVERWORLD) return null;
            MerchantOffer offer = new MerchantOffer(new ItemCost(Items.EMERALD, emeralds),
                    compass ? Optional.of(new ItemCost(Items.COMPASS)) : Optional.empty(), PendingMaps.placeholder(kind), maxUses, xp, 0.2F);
            PendingMaps.begin(level, offer, kind, trader.blockPosition());
            return offer;
        }
    }

    static boolean ruinKind(Kind kind) {
        return kind == Kind.RUINS || kind == Kind.BOILER_HOUSE || kind == Kind.DEEP_RUINS;
    }

    @Nullable
    static HolderSet<Structure> targets(ServerLevel level, Kind kind) {
        Registry<Structure> registry = level.registryAccess().registryOrThrow(Registries.STRUCTURE);
        return switch (kind) {
            case RUINS -> registry.getTag(ON_OLD_MAPS).orElse(null);
            case BOILER_HOUSE -> registry.getTag(BOILER_HOUSES).orElse(null);
            case DEAD_VILLAGE -> registry.getTag(DEAD_VILLAGES).orElse(null);
            case FORT -> registry.getHolder(FORT).<HolderSet<Structure>>map(HolderSet::direct).orElse(null);
            case MANOR -> registry.getHolder(MANOR).<HolderSet<Structure>>map(HolderSet::direct).orElse(null);
            // the ruins of the far band (tier 3): factories, icebreakers, derricks and the rest of the eternal frost
            case DEEP_RUINS -> HolderSet.direct(registry.holders()
                    .filter(h -> h.value() instanceof RuinStructure ruin && ruin.tier() >= 3)
                    .<Holder<Structure>>map(h -> h)
                    .toList());
        };
    }

    /**
     * A predicted target for a map, on the server thread: free when no other villager's map points to it and no player
     * has found the ruin yet. With take it is reserved for this map.
     */
    @Nullable
    static BlockPos claim(ServerLevel level, MapSearch.Candidate candidate, Kind kind, boolean take) {
        MapTargets taken = MapTargets.get(level);
        if (taken.isTaken(candidate.chunk())) return null;
        if (ruinKind(kind)) {
            RuinData.Entry entry = RuinData.get(level).peek(candidate.chunk().toLong());
            if (entry != null && !entry.found.isEmpty()) return null;
        }
        if (take) taken.take(candidate.chunk());
        return candidate.pos();
    }

    /** Turns a placeholder into the real map: centred on the target with its mark, or a map of the surroundings. */
    static void draw(ServerLevel level, ItemStack stack, @Nullable Kind kind, @Nullable BlockPos target, BlockPos around) {
        BlockPos centre = target != null ? target : around;
        ItemStack made = MapItem.create(level, centre.getX(), centre.getZ(), (byte) 2, true, true);
        stack.set(DataComponents.MAP_ID, made.get(DataComponents.MAP_ID));
        preview(level, stack, 4);
        boolean marked = target != null && kind != null;
        if (marked) MapItemSavedData.addTargetDecoration(stack, target, "+", kind.decoration);
        stack.set(DataComponents.ITEM_NAME, Component.translatable(marked ? kind.name : "item.frostescalation.local_map"));
        stack.remove(DataComponents.CUSTOM_DATA);
    }

    /** A search on the calling thread, for /frost villagers mapbench: the prediction, then the first free candidate. */
    record Bench(@Nullable BlockPos found, long searchMs, long confirmMs, int candidates) {}

    static Bench bench(ServerLevel level, Kind kind, BlockPos from, int rings) {
        long t0 = System.nanoTime();
        List<MapSearch.Candidate> candidates = MapSearch.candidates(level, kind, from, rings, 6, () -> false);
        long t1 = System.nanoTime();
        BlockPos found = null;
        for (MapSearch.Candidate candidate : candidates) {
            found = claim(level, candidate, kind, false);
            if (found != null) break;
        }
        return new Bench(found, (t1 - t0) / 1_000_000, (System.nanoTime() - t1) / 1_000_000, candidates.size());
    }

    /**
     * The look of a vanilla explorer map (water hatched, coasts drawn, land left blank) from one biome lookup every
     * stride pixels: with stride 4 a sixteenth of the 16384 lookups of MapItem.renderBiomePreviewMap. The coasts come
     * out a little blocky, like on an old hand-drawn map.
     */
    static void preview(ServerLevel level, ItemStack stack, int stride) {
        MapItemSavedData data = MapItem.getSavedData(stack, level);
        if (data == null || level.dimension() != data.dimension) return;
        int scale = 1 << data.scale;
        int x0 = data.centerX / scale - 64;
        int z0 = data.centerZ / scale - 64;
        boolean[] water = new boolean[128 * 128];
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (int j = 0; j < 128; j += stride) {
            for (int k = 0; k < 128; k += stride) {
                boolean wet = level.getBiome(pos.set((x0 + k + stride / 2) * scale, 0, (z0 + j + stride / 2) * scale)).is(BiomeTags.WATER_ON_MAP_OUTLINES);
                for (int a = j; a < Math.min(128, j + stride); a++) {
                    for (int b = k; b < Math.min(128, k + stride); b++) water[a * 128 + b] = wet;
                }
            }
        }
        for (int j = 1; j < 127; j++) {
            for (int k = 1; k < 127; k++) {
                int around = 0;
                for (int a = -1; a < 2; a++) {
                    for (int b = -1; b < 2; b++) {
                        if ((a != 0 || b != 0) && water[(j + a) * 128 + k + b]) around++;
                    }
                }
                MapColor.Brightness brightness = MapColor.Brightness.LOWEST;
                MapColor color = MapColor.NONE;
                if (water[j * 128 + k]) {
                    color = MapColor.COLOR_ORANGE;
                    if (around > 7 && k % 2 == 0) {
                        switch ((j + (int) (Mth.sin(k) * 7.0F)) / 8 % 5) {
                            case 0, 4 -> brightness = MapColor.Brightness.LOW;
                            case 1, 3 -> brightness = MapColor.Brightness.NORMAL;
                            case 2 -> brightness = MapColor.Brightness.HIGH;
                            default -> { }
                        }
                    } else if (around > 7) {
                        color = MapColor.NONE;
                    } else if (around > 5) {
                        brightness = MapColor.Brightness.NORMAL;
                    } else if (around > 1) {
                        brightness = MapColor.Brightness.LOW;
                    }
                } else if (around > 0) {
                    color = MapColor.COLOR_BROWN;
                    brightness = around > 3 ? MapColor.Brightness.NORMAL : MapColor.Brightness.LOWEST;
                }
                if (color != MapColor.NONE) data.setColor(j, k, color.getPackedId(brightness));
            }
        }
    }
}
