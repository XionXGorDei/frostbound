package dev.frostbound.escalation.furnace;

import java.util.HashMap;
import java.util.Map;
import java.util.OptionalDouble;

import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.event.level.LevelEvent;

/**
 * Heated rooms of the loaded furnaces, for the question "how warm is the air here?" (the Cold Sweat modifier asks it
 * for every player). Server thread only.
 */
public final class FurnaceRooms {
    private record Entry(HeatRoom room, double celsius) {}

    private static final Map<ResourceKey<Level>, Map<BlockPos, Entry>> ROOMS = new HashMap<>();

    private FurnaceRooms() {}

    static void put(Level level, BlockPos heart, HeatRoom room, double celsius) {
        if (!room.exists()) {
            remove(level, heart);
            return;
        }
        ROOMS.computeIfAbsent(level.dimension(), k -> new HashMap<>()).put(heart.immutable(), new Entry(room, celsius));
    }

    static void remove(Level level, BlockPos heart) {
        Map<BlockPos, Entry> map = ROOMS.get(level.dimension());
        if (map != null) map.remove(heart);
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

    static void onLevelUnload(LevelEvent.Unload event) {
        if (event.getLevel() instanceof Level level) ROOMS.remove(level.dimension());
    }
}
