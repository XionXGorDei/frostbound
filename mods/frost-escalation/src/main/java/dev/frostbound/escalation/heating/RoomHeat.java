package dev.frostbound.escalation.heating;

import dev.frostbound.escalation.furnace.FurnaceConfig;
import dev.frostbound.escalation.furnace.FurnaceRooms;
import dev.frostbound.escalation.furnace.HeatRoom;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.Level;

/**
 * The air of one heated room, the same lumped model as the settlement furnace:
 * {@code T_eq = T_out + P / UA, T(t + 1 s) = T_eq + (T - T_eq) * exp(-UA / C)}. The giver asks {@link #demand} how
 * much heat the room takes this second (all it can give while the room is below the target, then only what leaks out)
 * and calls {@link #step} with what it really got.
 */
public final class RoomHeat {
    private HeatRoom room = HeatRoom.NONE;
    private double celsius = Double.NaN;
    private double trendFrom = Double.NaN;
    private int trend;
    private int seconds;

    public HeatRoom room() {
        return room;
    }

    public void setRoom(HeatRoom room) {
        this.room = room;
    }

    public double celsius() {
        return celsius;
    }

    public void setCelsius(double celsius) {
        this.celsius = celsius;
    }

    public int trend() {
        return trend;
    }

    /** Heat the room would take this second, at most {@code most}. */
    public double demand(double outC, double[] factors, double most) {
        if (!room.exists()) return 0;
        double c = Double.isNaN(celsius) ? outC : celsius;
        double target = FurnaceConfig.TARGET.get();
        if (c < target) return most;
        return Math.min(most, Math.max(0, room.ua(factors) * (c - outC)));
    }

    public void step(double power, double outC, double[] factors) {
        if (!room.exists()) {
            celsius = outC;
            return;
        }
        if (Double.isNaN(celsius)) celsius = outC;
        double ua = room.ua(factors);
        double cap = Math.max(1, room.capacity());
        if (ua < 1e-6) {
            celsius += power / cap;
        } else {
            double eq = outC + power / ua;
            celsius = eq + (celsius - eq) * Math.exp(-ua / cap);
        }
        if (++seconds % 5 == 0 || Double.isNaN(trendFrom)) {
            double d = Double.isNaN(trendFrom) ? 0 : celsius - trendFrom;
            trend = d > 0.3 ? 1 : d < -0.3 ? -1 : 0;
            trendFrom = celsius;
        }
    }

    /** Tells Cold Sweat about this room, keyed by the block that heats it. */
    public void publish(Level level, BlockPos key) {
        FurnaceRooms.put(level, key, room, Double.isNaN(celsius) ? 0 : celsius);
    }
}
