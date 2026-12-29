package dev.frostbound.escalation.villager;

import java.util.Collections;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Queue;
import java.util.Set;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import org.jetbrains.annotations.Nullable;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.npc.AbstractVillager;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.entity.npc.VillagerProfession;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.item.trading.MerchantOffer;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.server.ServerStartingEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Map trades whose target is still being found. The offer is made at once with a placeholder ("Карта чертится…") and
 * waits out of stock; a background thread predicts the target (MapSearch), the server thread takes the first free one,
 * draws the map and opens the offer. Nothing of the search runs on the server thread and no chunk is generated for it.
 * When nothing is within reach, other kinds fall back to the nearest old ruin and ruins to a map of the surroundings.
 * Placeholders that outlived a restart are searched anew when a player turns to the trader.
 */
final class PendingMaps {
    private static final String MARKER = "frostescalation_pending_map";
    /** Candidates handed to the server thread per search, nearest first: the first free one is taken. */
    private static final int CANDIDATES = 6;

    private static final ExecutorService WORKER = Executors.newSingleThreadExecutor(r -> {
        Thread thread = new Thread(r, "Frost Escalation map search");
        thread.setDaemon(true);
        return thread;
    });
    private static final Queue<Job> READY = new ConcurrentLinkedQueue<>();
    private static final Set<MerchantOffer> BUSY = Collections.synchronizedSet(Collections.newSetFromMap(new IdentityHashMap<>()));
    private static volatile boolean stopping;

    private PendingMaps() {}

    private static final class Job {
        final ServerLevel level;
        final MerchantOffer offer;
        final StructureMaps.Kind kind;
        final BlockPos from;
        volatile List<MapSearch.Candidate> candidates = List.of();

        Job(ServerLevel level, MerchantOffer offer, StructureMaps.Kind kind, BlockPos from) {
            this.level = level;
            this.offer = offer;
            this.kind = kind;
            this.from = from;
        }
    }

    static ItemStack placeholder(StructureMaps.Kind kind) {
        ItemStack stack = new ItemStack(Items.FILLED_MAP);
        stack.set(DataComponents.ITEM_NAME, Component.translatable("item.frostescalation.map_drawing"));
        CompoundTag tag = new CompoundTag();
        tag.putString(MARKER, kind.name());
        stack.set(DataComponents.CUSTOM_DATA, CustomData.of(tag));
        return stack;
    }

    @Nullable
    static StructureMaps.Kind pendingKind(ItemStack stack) {
        CustomData data = stack.get(DataComponents.CUSTOM_DATA);
        if (data == null || !data.contains(MARKER)) return null;
        try {
            return StructureMaps.Kind.valueOf(data.copyTag().getString(MARKER));
        } catch (IllegalArgumentException e) {
            return null;
        }
    }

    /** From a trade listing on the server thread: the offer starts locked, the search goes to the background. */
    static void begin(ServerLevel level, MerchantOffer offer, StructureMaps.Kind kind, BlockPos from) {
        offer.setToOutOfStock();
        submit(new Job(level, offer, kind, from));
    }

    private static void submit(Job job) {
        BUSY.add(job.offer);
        int rings = StructureMaps.ruinKind(job.kind) ? VillagersConfig.ruinRings() : VillagersConfig.settlementRings();
        WORKER.execute(() -> {
            long start = System.nanoTime();
            try {
                job.candidates = MapSearch.candidates(job.level, job.kind, job.from, rings, CANDIDATES, () -> stopping);
            } catch (Exception e) {
                FrostEscalation.LOGGER.warn("winter trades: map search {} from {} failed", job.kind, job.from.toShortString(), e);
            }
            long ms = (System.nanoTime() - start) / 1_000_000;
            if (ms >= VillagersConfig.slowSearchMs()) {
                FrostEscalation.LOGGER.info("winter trades: map search {} from {} took {} ms in the background, {} candidates", job.kind,
                        job.from.toShortString(), ms, job.candidates.size());
            }
            if (!stopping) READY.add(job);
        });
    }

    /** Server tick: one finished search is turned into its map. */
    static void tick(ServerTickEvent.Post event) {
        Job job = READY.poll();
        if (job == null) return;
        for (MapSearch.Candidate candidate : job.candidates) {
            BlockPos target = StructureMaps.claim(job.level, candidate, job.kind, true);
            if (target != null) {
                finish(job, job.kind, target);
                return;
            }
        }
        if (job.kind != StructureMaps.Kind.RUINS) {
            submit(new Job(job.level, job.offer, StructureMaps.Kind.RUINS, job.from));
        } else {
            finish(job, null, null);
        }
    }

    private static void finish(Job job, @Nullable StructureMaps.Kind kind, @Nullable BlockPos target) {
        StructureMaps.draw(job.level, job.offer.getResult(), kind, target, job.from);
        job.offer.resetUses();
        BUSY.remove(job.offer);
    }

    /** A player turns to a trader: placeholders left from before a restart are locked again and searched anew. */
    static void onInteract(PlayerInteractEvent.EntityInteract event) {
        if (!(event.getTarget() instanceof AbstractVillager merchant) || !(event.getLevel() instanceof ServerLevel level)) return;
        if (merchant instanceof Villager villager && (villager.isBaby() || villager.getVillagerData().getProfession() == VillagerProfession.NONE)) return;
        for (MerchantOffer offer : merchant.getOffers()) {
            StructureMaps.Kind kind = pendingKind(offer.getResult());
            if (kind != null && !BUSY.contains(offer)) begin(level, offer, kind, merchant.blockPosition());
        }
    }

    static void onServerStarting(ServerStartingEvent event) {
        stopping = false;
    }

    static void onServerStopping(ServerStoppingEvent event) {
        stopping = true;
        READY.clear();
        BUSY.clear();
    }
}
