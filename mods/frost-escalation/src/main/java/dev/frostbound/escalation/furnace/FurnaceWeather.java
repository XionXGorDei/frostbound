package dev.frostbound.escalation.furnace;

import java.util.Arrays;

import dev.frostbound.escalation.ruin.Ruins;
import dev.frostbound.escalation.weather.Wind;
import dev.frostbound.escalation.world.WorldDays;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.Level;

/** What the blizzard and the Frost Night do to the outside air and to the openings of a room. */
public final class FurnaceWeather {
    private FurnaceWeather() {}

    public static boolean blizzard(ServerLevel level) {
        return level.dimension() == Level.OVERWORLD && WorldDays.get(level.getServer()).blizzardActive();
    }

    public static boolean frostNight(ServerLevel level) {
        return level.dimension() == Level.OVERWORLD && WorldDays.get(level.getServer()).nightActive();
    }

    /** Degrees Celsius added to the outside air around furnaces (negative). */
    public static double outsideOffset(ServerLevel level) {
        double offset = 0;
        if (blizzard(level)) offset += FurnaceConfig.BLIZZARD_OUTSIDE.get();
        if (frostNight(level)) offset += FurnaceConfig.FROST_NIGHT_OUTSIDE.get();
        return offset;
    }

    /**
     * How many times openings facing each direction lose heat: one in calm weather; in a blizzard more, and most on
     * the side the wind blows into (the wind of Wind.java, the same for everybody).
     */
    public static double[] openingFactors(ServerLevel level) {
        double[] factors = new double[6];
        if (!blizzard(level)) {
            Arrays.fill(factors, 1.0);
            return factors;
        }
        double storm = FurnaceConfig.BLIZZARD_OPENINGS.get(), windward = FurnaceConfig.WINDWARD_OPENINGS.get();
        double angle = Wind.angle(WorldDays.get(level.getServer()).day(), level.getGameTime());
        double wx = Math.cos(angle), wz = Math.sin(angle);
        for (Direction d : Direction.values()) {
            // an opening whose outside faces against the wind gets the wind blown into it
            double against = -(d.getStepX() * wx + d.getStepZ() * wz);
            factors[d.ordinal()] = against > 0.5 ? windward : storm;
        }
        return factors;
    }

    /** Degrees Celsius a player under the open sky feels on top of the biome (Cold Sweat), negative or zero. */
    public static double playerOffset(ServerPlayer player) {
        if (!FurnaceConfig.PLAYER_WEATHER_COLD.get() || !(player.level() instanceof ServerLevel level)) return 0;
        if (!level.canSeeSky(BlockPos.containing(player.getEyePosition()))) return 0;
        double offset = 0;
        if (blizzard(level) || Ruins.inStorm(player)) offset += FurnaceConfig.BLIZZARD_OUTSIDE.get();
        if (frostNight(level)) offset += FurnaceConfig.FROST_NIGHT_OUTSIDE.get();
        return offset;
    }
}
