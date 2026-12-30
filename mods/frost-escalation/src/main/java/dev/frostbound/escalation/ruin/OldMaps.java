package dev.frostbound.escalation.ruin;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.CancellationException;
import java.util.concurrent.CompletionException;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.ChatFormatting;
import net.minecraft.Util;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.HolderSet;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.BiomeTags;
import net.minecraft.tags.TagKey;
import net.minecraft.util.Mth;
import net.minecraft.world.Container;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ResultSlot;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.biome.BiomeManager;
import net.minecraft.world.level.biome.BiomeSource;
import net.minecraft.world.level.biome.Climate;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.saveddata.maps.MapDecorationType;
import net.minecraft.world.level.saveddata.maps.MapDecorationTypes;
import net.minecraft.world.level.saveddata.maps.MapId;
import net.minecraft.world.level.saveddata.maps.MapItemSavedData;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Old maps from loot, made without holding the server thread. The loot function puts an unread map in place of the empty
 * one (a filled map without a picture: blank parchment in the hand, "the ink is still coming through") and queues the
 * search for the nearest free ruin from the chest. Searches run one at a time, so every map passes over the ruins the
 * earlier ones took, as the synchronous search did; the picture is drawn on a worker thread too. The finished map takes the
 * unread one's place in the container it came from or with a player carrying it. An unread map whose search was lost (a
 * restart) starts it again once a player carries it, and gets the same ruin: the reservation is kept in RuinData.
 */
public final class OldMaps {
    private static final String KEY = "frostescalation:old_map";
    private static final int SCAN_TICKS = 10;
    /** Finished maps nobody has picked up yet are kept up to this many; an older one draws itself again when it turns up. */
    private static final int READY_MAX = 256;

    private static final ArrayDeque<Request> QUEUE = new ArrayDeque<>();
    /** Queued or running. */
    private static final Set<UUID> PENDING = new HashSet<>();
    private static final Map<UUID, Finished> READY = new LinkedHashMap<>(16, 0.75f, false) {
        @Override
        protected boolean removeEldestEntry(Map.Entry<UUID, Finished> eldest) {
            return size() > READY_MAX;
        }
    };
    private static boolean searching;

    private OldMaps() {}

    /** What a map searches for and from where; the unread map carries it too, so the search can start again. */
    private record Request(UUID id, ResourceKey<Level> dimension, BlockPos origin, TagKey<Structure> destination, int radius, byte zoom,
                           ResourceLocation decoration) {
        CompoundTag save() {
            CompoundTag tag = new CompoundTag();
            tag.putUUID("id", id);
            tag.putString("dimension", dimension.location().toString());
            tag.putInt("x", origin.getX());
            tag.putInt("y", origin.getY());
            tag.putInt("z", origin.getZ());
            tag.putString("destination", destination.location().toString());
            tag.putInt("radius", radius);
            tag.putByte("zoom", zoom);
            tag.putString("decoration", decoration.toString());
            return tag;
        }

        static Request load(CompoundTag tag) {
            ResourceLocation dimension = ResourceLocation.tryParse(tag.getString("dimension"));
            ResourceLocation destination = ResourceLocation.tryParse(tag.getString("destination"));
            ResourceLocation decoration = ResourceLocation.tryParse(tag.getString("decoration"));
            if (!tag.hasUUID("id") || dimension == null || destination == null || decoration == null) return null;
            return new Request(tag.getUUID("id"), ResourceKey.create(Registries.DIMENSION, dimension),
                    new BlockPos(tag.getInt("x"), tag.getInt("y"), tag.getInt("z")), TagKey.create(Registries.STRUCTURE, destination),
                    tag.getInt("radius"), tag.getByte("zoom"), decoration);
        }
    }

    /** data: the drawn picture, not registered until somebody gets the map (null: no ruin within reach). */
    private static final class Finished {
        final Request request;
        final MapItemSavedData data;
        final BlockPos target;
        MapId id;

        Finished(Request request, MapItemSavedData data, BlockPos target) {
            this.request = request;
            this.data = data;
            this.target = target;
        }
    }

    /** From the loot function: the unread map that takes the empty one's place. Its search starts right away. */
    public static ItemStack unread(ServerLevel level, BlockPos origin, TagKey<Structure> destination, Holder<MapDecorationType> decoration,
                                   byte zoom, int radius) {
        ResourceLocation type = decoration.unwrapKey().map(ResourceKey::location).orElse(ResourceLocation.withDefaultNamespace("red_x"));
        Request request = new Request(UUID.randomUUID(), level.dimension(), origin, destination, radius, zoom, type);
        ItemStack map = new ItemStack(Items.FILLED_MAP);
        CompoundTag tag = new CompoundTag();
        tag.put(KEY, request.save());
        CustomData.set(DataComponents.CUSTOM_DATA, map, tag);
        map.set(DataComponents.LORE, new ItemLore(List.of(Component.translatable("item.frostescalation.old_map.unread")
                .withStyle(ChatFormatting.GRAY, ChatFormatting.ITALIC))));
        MinecraftServer server = level.getServer();
        server.execute(() -> queue(server, request));
        return map;
    }

    private static Request requestOf(ItemStack stack) {
        if (!stack.is(Items.FILLED_MAP) || stack.has(DataComponents.MAP_ID)) return null;
        CustomData data = stack.get(DataComponents.CUSTOM_DATA);
        return data != null && data.contains(KEY) ? Request.load(data.copyTag().getCompound(KEY)) : null;
    }

    private static void queue(MinecraftServer server, Request request) {
        if (READY.containsKey(request.id()) || !PENDING.add(request.id())) return;
        QUEUE.add(request);
        next(server);
    }

    private static void next(MinecraftServer server) {
        if (searching || QUEUE.isEmpty()) return;
        Request request = QUEUE.poll();
        ServerLevel level = server.getLevel(request.dimension());
        HolderSet<Structure> targets = level == null ? null
                : level.registryAccess().registryOrThrow(Registries.STRUCTURE).getTag(request.destination()).orElse(null);
        if (targets == null) {
            PENDING.remove(request.id());
            READY.put(request.id(), new Finished(request, null, null));
            next(server);
            return;
        }
        searching = true;
        long started = Util.getNanos();
        RuinSearch.findForMap(level, targets, request.origin(), request.radius(), request.id())
                .thenApplyAsync(hit -> hit == null ? new Finished(request, null, null) : draw(level, request, hit.centre()), Util.backgroundExecutor())
                .whenComplete((result, error) -> server.execute(() -> {
                    if (!server.isSameThread()) return;
                    searching = false;
                    Throwable cause = error instanceof CompletionException ? error.getCause() : error;
                    if (cause instanceof CancellationException) return;
                    Finished finished = result;
                    if (cause != null) {
                        // An empty map rather than a search that fails again every half second.
                        FrostEscalation.LOGGER.error("Old map search failed", cause);
                        finished = new Finished(request, null, null);
                    }
                    done(server, finished, Util.getNanos() - started);
                    next(server);
                }));
    }

    /**
     * Worker thread: the map's picture as MapItem.renderBiomePreviewMap draws it. The biomes come from the generator, as the
     * level gives them for chunks that are not loaded; 16384 biome lookups were a good part of what a map cost the server.
     */
    private static Finished draw(ServerLevel level, Request request, BlockPos target) {
        MapItemSavedData data = MapItemSavedData.createFresh(target.getX(), target.getZ(), request.zoom(), true, true, level.dimension());
        BiomeSource source = level.getChunkSource().getGenerator().getBiomeSource();
        Climate.Sampler sampler = level.getChunkSource().randomState().sampler();
        BiomeManager biomes = level.getBiomeManager().withDifferentSource((x, y, z) -> source.getNoiseBiome(x, y, z, sampler));
        int scale = 1 << data.scale;
        int left = data.centerX / scale - 64;
        int top = data.centerZ / scale - 64;
        boolean[] water = new boolean[128 * 128];
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (int z = 0; z < 128; z++) {
            for (int x = 0; x < 128; x++) {
                water[z * 128 + x] = biomes.getBiome(pos.set((left + x) * scale, 0, (top + z) * scale)).is(BiomeTags.WATER_ON_MAP_OUTLINES);
            }
        }
        for (int x = 1; x < 127; x++) {
            for (int z = 1; z < 127; z++) {
                int around = 0;
                for (int dx = -1; dx < 2; dx++) {
                    for (int dz = -1; dz < 2; dz++) {
                        if ((dx != 0 || dz != 0) && water[(z + dz) * 128 + x + dx]) around++;
                    }
                }
                MapColor.Brightness brightness = MapColor.Brightness.LOWEST;
                MapColor color = MapColor.NONE;
                if (water[z * 128 + x]) {
                    color = MapColor.COLOR_ORANGE;
                    if (around > 7 && z % 2 == 0) {
                        switch ((x + (int) (Mth.sin((float) z + 0.0F) * 7.0F)) / 8 % 5) {
                            case 0, 4 -> brightness = MapColor.Brightness.LOW;
                            case 1, 3 -> brightness = MapColor.Brightness.NORMAL;
                            case 2 -> brightness = MapColor.Brightness.HIGH;
                            default -> {}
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
                if (color != MapColor.NONE) data.setColor(x, z, color.getPackedId(brightness));
            }
        }
        return new Finished(request, data, target);
    }

    private static void done(MinecraftServer server, Finished finished, long nanos) {
        Request r = finished.request;
        PENDING.remove(r.id());
        READY.put(r.id(), finished);
        FrostEscalation.LOGGER.debug("[old map] {} from {} ({} r{}): {} ({} s)", r.id().toString().substring(0, 8), r.origin().toShortString(),
                r.destination().location(), r.radius(), finished.target == null ? "nothing in reach" : finished.target.toShortString(),
                String.format(Locale.ROOT, "%.1f", nanos / 1e9));
        deliver(server);
    }

    /** The finished map for this unread one: the loot table's name and an anvil rename stay, the count too. */
    private static ItemStack finish(MinecraftServer server, Finished finished, ItemStack unread) {
        ItemStack map;
        if (finished.data == null) {
            map = new ItemStack(Items.MAP);
        } else {
            ServerLevel level = server.getLevel(finished.request.dimension());
            if (level == null) return unread;
            if (finished.id == null) {
                finished.id = level.getFreeMapId();
                level.setMapData(finished.id, finished.data);
            }
            map = new ItemStack(Items.FILLED_MAP);
            map.set(DataComponents.MAP_ID, finished.id);
            Holder<MapDecorationType> type = BuiltInRegistries.MAP_DECORATION_TYPE.getHolder(finished.request.decoration())
                    .<Holder<MapDecorationType>>map(h -> h).orElse(MapDecorationTypes.RED_X);
            MapItemSavedData.addTargetDecoration(map, finished.target, "+", type);
        }
        map.setCount(unread.getCount());
        if (unread.has(DataComponents.ITEM_NAME)) map.set(DataComponents.ITEM_NAME, unread.get(DataComponents.ITEM_NAME));
        if (unread.has(DataComponents.CUSTOM_NAME)) map.set(DataComponents.CUSTOM_NAME, unread.get(DataComponents.CUSTOM_NAME));
        return map;
    }

    /**
     * Puts finished maps in the place of their unread ones, in the container each came from (when it is loaded) and with
     * players. An unread map a player carries that nobody is working on starts its search again.
     */
    private static void deliver(MinecraftServer server) {
        Set<UUID> delivered = new HashSet<>();
        List<Request> lost = new ArrayList<>();
        for (Finished finished : List.copyOf(READY.values())) {
            ServerLevel level = server.getLevel(finished.request.dimension());
            BlockPos origin = finished.request.origin();
            if (level == null || !level.isLoaded(origin) || !(level.getBlockEntity(origin) instanceof Container container)) continue;
            for (int i = 0; i < container.getContainerSize(); i++) {
                Request r = requestOf(container.getItem(i));
                if (r == null || !r.id().equals(finished.request.id())) continue;
                container.setItem(i, finish(server, finished, container.getItem(i)));
                container.setChanged();
                delivered.add(r.id());
            }
        }
        for (ServerPlayer player : server.getPlayerList().getPlayers()) {
            for (int i = 0; i < player.getInventory().getContainerSize(); i++) {
                ItemStack done = update(server, player.getInventory().getItem(i), delivered, lost);
                if (done != null) player.getInventory().setItem(i, done);
            }
            AbstractContainerMenu menu = player.containerMenu;
            for (Slot slot : menu.slots) {
                if (slot.container == player.getInventory() || slot instanceof ResultSlot) continue;
                ItemStack done = update(server, slot.getItem(), delivered, lost);
                if (done != null) slot.set(done);
            }
            ItemStack done = update(server, menu.getCarried(), delivered, lost);
            if (done != null) menu.setCarried(done);
        }
        delivered.forEach(READY::remove);
        lost.forEach(r -> queue(server, r));
    }

    /** The finished map for an unread one, or null to leave it: still searching, or nobody is (then it goes to `lost`). */
    private static ItemStack update(MinecraftServer server, ItemStack stack, Set<UUID> delivered, List<Request> lost) {
        Request r = requestOf(stack);
        if (r == null) return null;
        Finished finished = READY.get(r.id());
        if (finished == null) {
            if (!PENDING.contains(r.id())) lost.add(r);
            return null;
        }
        delivered.add(r.id());
        return finish(server, finished, stack);
    }

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        if (event.getServer().getTickCount() % SCAN_TICKS == 0) deliver(event.getServer());
    }

    @SubscribeEvent
    public static void onServerStopping(ServerStoppingEvent event) {
        QUEUE.clear();
        PENDING.clear();
        READY.clear();
        searching = false;
    }
}
