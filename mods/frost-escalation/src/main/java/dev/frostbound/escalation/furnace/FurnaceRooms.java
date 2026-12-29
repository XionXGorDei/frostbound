package dev.frostbound.escalation.furnace;

import java.util.HashMap;
import java.util.Map;
import java.util.OptionalDouble;

import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.level.LevelEvent;

/**
 * Heated rooms and burning bodies of the loaded furnaces, for the question "how warm is it here?" (the Cold Sweat
 * modifier asks it for every player). Server thread only.
 */
public final class FurnaceRooms {
    private record Entry(HeatRoom room, double celsius) {}

    /** A burning furnace body: it warms whoever stands close, room or no room. */
    private record Heater(AABB body, double celsius, double radius) {}

    private static final Map<ResourceKey<Level>, Map<BlockPos, Entry>> ROOMS = new HashMap<>();
    private static final Map<ResourceKey<Level>, Map<BlockPos, Heater>> HEATERS = new HashMap<>();

    private FurnaceRooms() {}

    public static void put(Level level, BlockPos heart, HeatRoom room, double celsius) {
        if (!room.exists()) {
            Map<BlockPos, Entry> map = ROOMS.get(level.dimension());
            if (map != null) map.remove(heart);
            return;
        }
        ROOMS.computeIfAbsent(level.dimension(), k -> new HashMap<>()).put(heart.immutable(), new Entry(room, celsius));
    }

    /** {@code celsius} at the casing, fading to nothing at {@code radius} blocks from it; 0 removes the heater. */
    public static void heat(Level level, BlockPos heart, AABB body, double celsius, double radius) {
        if (celsius <= 0) {
            Map<BlockPos, Heater> map = HEATERS.get(level.dimension());
            if (map != null) map.remove(heart);
            return;
        }
        HEATERS.computeIfAbsent(level.dimension(), k -> new HashMap<>()).put(heart.immutable(), new Heater(body, celsius, radius));
    }

    public static void remove(Level level, BlockPos heart) {
        Map<BlockPos, Entry> rooms = ROOMS.get(level.dimension());
        if (rooms != null) rooms.remove(heart);
        Map<BlockPos, Heater> heaters = HEATERS.get(level.dimension());
        if (heaters != null) heaters.remove(heart);
    }

    /** Air temperature of the warmest heated room containing the feet or the head at {@code feet}. */
    public static OptionalDouble celsiusAt(Level level, BlockPos feet) {
        Map<BlockPos, Entry> map = ROOMS.get(level.dimension());
        if (map == null || map.isEmpty()) return OptionalDouble.empty();
        BlockPos head = feet.above();
        double best = Double.NEGATIVE_INFINITY;
        for (Entry e : map.values()) {
            if (e.room().contains(feet) || e.room().contains(head)) best = Math.max(best, e.celsius());
        }
        return best == Double.NEGATIVE_INFINITY ? OptionalDouble.empty() : OptionalDouble.of(best);
    }

    /** Degrees added by the hottest burning furnace near {@code pos}: full at the casing, gone at its radius. */
    public static double radiantAt(Level level, Vec3 pos) {
        Map<BlockPos, Heater> map = HEATERS.get(level.dimension());
        if (map == null || map.isEmpty()) return 0;
        double best = 0;
        for (Heater h : map.values()) {
            double dx = Math.max(0, Math.max(h.body().minX - pos.x, pos.x - h.body().maxX));
            double dy = Math.max(0, Math.max(h.body().minY - pos.y, pos.y - h.body().maxY));
            double dz = Math.max(0, Math.max(h.body().minZ - pos.z, pos.z - h.body().maxZ));
            double d = Math.sqrt(dx * dx + dy * dy + dz * dz);
            if (d < h.radius()) best = Math.max(best, h.celsius() * (1 - d / h.radius()));
        }
        return best;
    }

    static void onLevelUnload(LevelEvent.Unload event) {
        if (event.getLevel() instanceof Level level) {
            ROOMS.remove(level.dimension());
            HEATERS.remove(level.dimension());
        }
    }
}
