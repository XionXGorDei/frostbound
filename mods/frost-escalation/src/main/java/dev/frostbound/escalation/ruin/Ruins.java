package dev.frostbound.escalation.ruin;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.EnumSet;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

import dev.frostbound.escalation.Config;
import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.ModTags;
import dev.frostbound.escalation.item.ModItems;
import dev.frostbound.escalation.mob.MobScaling;
import dev.frostbound.escalation.mob.Trait;
import dev.frostbound.escalation.net.StormPayload;
import dev.frostbound.escalation.stat.ModStats;
import dev.frostbound.escalation.weather.Blizzard;
import net.minecraft.ChatFormatting;
import net.minecraft.advancements.AdvancementHolder;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * What happens around ruins at runtime. Every 2 seconds each overworld player looks for ruins started in nearby loaded
 * chunks: coming close counts the ruin as found (stat, advancements), the first player to come close wakes its guard,
 * and tier 3 ruins wrap everyone near them in a blizzard that never ends.
 */
public final class Ruins {
    private static final int INTERVAL = 40;
    private static final String GUARDIAN_TAG = "frostescalation:ruin_guardian";
    private static final Set<UUID> IN_STORM = new HashSet<>();

    public record Found(StructureStart start, RuinStructure ruin, double distance) {
        public long key() {
            return start.getChunkPos().toLong();
        }

        public BoundingBox box() {
            return footprint(start);
        }
    }

    /**
     * The ruin's own blocks. StructureStart.getBoundingBox() is inflated by 12 for terrain adaptation, which would put
     * every radius 12 blocks further out than configured.
     */
    public static BoundingBox footprint(StructureStart start) {
        return BoundingBox.encapsulatingBoxes(start.getPieces().stream().map(StructurePiece::getBoundingBox).toList())
                .orElse(start.getBoundingBox());
    }

    private Ruins() {}

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        MinecraftServer server = event.getServer();
        if (server.getTickCount() % INTERVAL != 0) return;
        ServerLevel level = server.overworld();
        int discovery = Config.RUIN_DISCOVERY_RADIUS.get();
        int guardRadius = Config.RUIN_GUARD_RADIUS.get();
        int stormRadius = Config.RUIN_STORM_RADIUS.get();
        int scan = Math.max(discovery, Math.max(guardRadius, stormRadius));
        for (ServerPlayer player : server.getPlayerList().getPlayers()) {
            boolean storm = false;
            if (player.level() == level && !player.isSpectator()) {
                for (Found found : nearby(level, player.blockPosition(), scan)) {
                    if (found.distance() <= discovery) discover(level, player, found);
                    if (found.distance() <= guardRadius && !player.isCreative()) wakeGuard(level, player, found);
                    if (found.ruin().tier() >= 3 && found.distance() <= stormRadius) storm = true;
                }
            }
            setStorm(player, storm);
        }
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        IN_STORM.remove(event.getEntity().getUUID());
    }

    @SubscribeEvent
    public static void onDrops(LivingDropsEvent event) {
        if (!event.getEntity().getPersistentData().getBoolean(GUARDIAN_TAG)) return;
        Entity dead = event.getEntity();
        event.getDrops().add(new ItemEntity(dead.level(), dead.getX(), dead.getY(), dead.getZ(), new ItemStack(ModItems.THERMAL_ELEMENT.get())));
    }

    public static boolean inStorm(ServerPlayer player) {
        return IN_STORM.contains(player.getUUID());
    }

    public static boolean anyInStorm() {
        return !IN_STORM.isEmpty();
    }

    /** The ruin whose pieces contain this position, or null. */
    public static RuinStructure ruinAt(ServerLevel level, BlockPos pos) {
        StructureStart start = level.structureManager().getStructureWithPieceAt(pos, ModTags.RUINS);
        return start.isValid() && start.getStructure() instanceof RuinStructure ruin ? ruin : null;
    }

    /** Ruins within this horizontal distance (to their bounding box) whose start chunk is loaded, nearest first. */
    public static List<Found> nearby(ServerLevel level, BlockPos pos, int radius) {
        List<Found> out = new ArrayList<>();
        int r = (radius + 48) >> 4;
        ChunkPos centre = new ChunkPos(pos);
        for (int dx = -r; dx <= r; dx++) {
            for (int dz = -r; dz <= r; dz++) {
                LevelChunk chunk = level.getChunkSource().getChunkNow(centre.x + dx, centre.z + dz);
                if (chunk == null) continue;
                for (Map.Entry<Structure, StructureStart> e : chunk.getAllStarts().entrySet()) {
                    if (!(e.getKey() instanceof RuinStructure ruin) || !e.getValue().isValid()) continue;
                    double d = distance(footprint(e.getValue()), pos);
                    if (d <= radius) out.add(new Found(e.getValue(), ruin, d));
                }
            }
        }
        out.sort(Comparator.comparingDouble(Found::distance));
        return out;
    }

    private static double distance(BoundingBox box, BlockPos pos) {
        int dx = Math.max(0, Math.max(box.minX() - pos.getX(), pos.getX() - box.maxX()));
        int dz = Math.max(0, Math.max(box.minZ() - pos.getZ(), pos.getZ() - box.maxZ()));
        return Math.sqrt(dx * dx + dz * dz);
    }

    public static Component kindName(RuinStructure ruin) {
        return Component.translatable("ruin.frostescalation." + ruin.kind());
    }

    public static Component tierName(int tier) {
        return Component.translatable("ruin.frostescalation.tier" + tier);
    }

    private static void discover(ServerLevel level, ServerPlayer player, Found found) {
        RuinData data = RuinData.get(level);
        if (!data.entry(found.key()).found.add(player.getUUID())) return;
        data.setDirty();
        player.awardStat(ModStats.RUINS_FOUND.get());
        player.sendSystemMessage(Component.translatable("message.frostescalation.ruin_found",
                kindName(found.ruin()).copy().withStyle(ChatFormatting.GOLD), tierName(found.ruin().tier())).withStyle(ChatFormatting.AQUA));
        player.playNotifySound(SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.PLAYERS, 1f, 0.6f);
        award(player, "ruins/first_ruin");
        if (player.getStats().getValue(Stats.CUSTOM.get(ModStats.RUINS_FOUND.get())) >= 3) award(player, "ruins/three_ruins");
        if (found.ruin().kind().equals("boiler")) award(player, "ruins/boiler_house");
        if (found.ruin().tier() >= 3) award(player, "ruins/deep_frost");
    }

    private static void award(ServerPlayer player, String path) {
        AdvancementHolder advancement = player.server.getAdvancements().get(FrostEscalation.id(path));
        if (advancement != null) player.getAdvancements().award(advancement, "found");
    }

    /** Once per ruin. Tier 1: a coin flip for one elite; tier 2: two elites; tier 3: three or four and a Ruin Guardian. */
    private static void wakeGuard(ServerLevel level, ServerPlayer player, Found found) {
        RuinData data = RuinData.get(level);
        RuinData.Entry entry = data.entry(found.key());
        if (entry.guarded) return;
        entry.guarded = true;
        data.setDirty();

        RandomSource random = level.random;
        int tier = found.ruin().tier();
        int elites = switch (tier) {
            case 1 -> random.nextBoolean() ? 1 : 0;
            case 2 -> 2;
            default -> 3 + random.nextInt(2);
        };
        BlockPos centre = found.box().getCenter();
        List<? extends String> pool = Config.RUIN_GUARD_MOBS.get();
        int spawned = 0;
        for (int i = 0; i < elites && !pool.isEmpty(); i++) {
            int traits = tier == 1 ? 1 : tier == 2 ? 1 + random.nextInt(2) : 2;
            if (spawnGuard(level, player, centre, pool.get(random.nextInt(pool.size())), traits) != null) spawned++;
        }
        if (tier >= 3) {
            Mob guardian = spawnGuard(level, player, centre, Config.RUIN_GUARDIAN_MOB.get(), 3);
            if (guardian != null) {
                makeGuardian(guardian);
                spawned++;
            }
        }
        if (spawned == 0) return;
        for (ServerPlayer near : level.players()) {
            if (near.distanceToSqr(centre.getX(), centre.getY(), centre.getZ()) > 64 * 64) continue;
            near.displayClientMessage(Component.translatable("message.frostescalation.ruin_guard").withStyle(ChatFormatting.RED), true);
            near.playNotifySound(SoundEvents.RAID_HORN.value(), SoundSource.HOSTILE, 0.5f, 1.3f);
        }
    }

    private static Mob spawnGuard(ServerLevel level, ServerPlayer player, BlockPos centre, String id, int traits) {
        EntityType<?> type = EntityType.byString(id).orElse(null);
        if (type == null) return null;
        RandomSource random = level.random;
        BlockPos spot = null;
        for (int i = 0; i < 8 && spot == null; i++) spot = Blizzard.surfaceSpot(level, centre, random, 3, 12);
        if (spot == null) spot = level.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, centre);
        // Spawned with no_elite so the random roll on join does not add its own traits.
        Entity entity = type.create(level, e -> e.getPersistentData().putBoolean(MobScaling.NO_ELITE_TAG, true),
                spot, MobSpawnType.EVENT, true, false);
        if (!(entity instanceof Mob mob)) {
            if (entity != null) entity.discard();
            return null;
        }
        mob.setPersistenceRequired();
        level.addFreshEntityWithPassengers(mob);
        MobScaling.makeElite(mob, MobScaling.rollTraits(random, traits));
        mob.setTarget(player);
        return mob;
    }

    private static void makeGuardian(Mob mob) {
        mob.getPersistentData().putBoolean(GUARDIAN_TAG, true);
        AttributeInstance health = mob.getAttribute(Attributes.MAX_HEALTH);
        if (health != null) {
            health.addPermanentModifier(new AttributeModifier(FrostEscalation.id("ruin_guardian_health"),
                    Config.RUIN_GUARDIAN_HEALTH.get() - 1, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
            mob.setHealth(mob.getMaxHealth());
        }
        MutableComponent name = Component.translatable("entity.frostescalation.ruin_guardian").append(" ❄ ");
        EnumSet<Trait> traits = Trait.of(mob);
        boolean first = true;
        for (Trait t : traits) {
            if (!first) name.append(" · ");
            name.append(t.title());
            first = false;
        }
        mob.setCustomName(name.withStyle(ChatFormatting.GOLD));
    }

    private static void setStorm(ServerPlayer player, boolean storm) {
        boolean was = IN_STORM.contains(player.getUUID());
        if (storm == was) return;
        if (storm) {
            IN_STORM.add(player.getUUID());
            player.displayClientMessage(Component.translatable("message.frostescalation.eye_of_storm").withStyle(ChatFormatting.AQUA), true);
        } else {
            IN_STORM.remove(player.getUUID());
        }
        PacketDistributor.sendToPlayer(player, new StormPayload(storm));
    }
}
