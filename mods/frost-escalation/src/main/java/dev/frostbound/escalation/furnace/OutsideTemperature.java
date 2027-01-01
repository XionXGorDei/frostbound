package dev.frostbound.escalation.furnace;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;

/**
 * Temperature of the outside air near a furnace, in Celsius, before the weather offsets. With Cold Sweat it is Cold
 * Sweat's own world temperature (biome, height, time of day, season); without it a rough guess from the biome, so
 * the furnace also works in a development run without the pack.
 */
public final class OutsideTemperature {
    public interface Provider {
        double celsius(ServerLevel level, BlockPos pos);
    }

    static Provider provider = OutsideTemperature::fromBiome;

    private OutsideTemperature() {}

    public static void use(Provider p) {
        provider = p;
    }

    public static double at(ServerLevel level, BlockPos pos) {
        return provider.celsius(level, pos) + FurnaceWeather.outsideOffset(level);
    }

    /** The air now without the weather offsets (blizzard, Frost Night): for the weather station's forecast. */
    public static double base(ServerLevel level, BlockPos pos) {
        return provider.celsius(level, pos);
    }

    /** Snowy plains (0.0) about -15 C, plains (0.8) about +9 C; a few degrees warmer at noon. */
    private static double fromBiome(ServerLevel level, BlockPos pos) {
        double base = (level.getBiome(pos).value().getBaseTemperature() - 0.5) * 30.0;
        double time = (level.getDayTime() % 24000L) / 24000.0;
        return base + 3.0 * Math.sin(time * Math.PI * 2);
    }
}
