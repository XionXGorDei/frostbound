package dev.frostbound.escalation.station;

import dev.frostbound.escalation.Config;
import dev.frostbound.escalation.furnace.FurnaceConfig;
import dev.frostbound.escalation.furnace.OutsideTemperature;
import dev.frostbound.escalation.siege.FrostNight;
import dev.frostbound.escalation.world.WorldDays;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.storage.ServerLevelData;

/**
 * The weather station's forecast: hour by hour for the coming day, the outside air, snowfall, blizzards and the Frost
 * Night. Blizzards are rolled ahead (weather.Blizzard.schedule), the Frost Night comes on a known day at dusk,
 * snowfall follows the vanilla weather clock, and the air follows Cold Sweat's curve of the day (hottest and coldest
 * time of its config, the biome's range), shifted so that it matches the air measured now.
 */
public final class WeatherForecast {
    public static final int F_SNOW = 1, F_BLIZZARD = 2, F_NIGHT = 4;
    public static final int HOUR = 1000;

    /** Air of the day's curve at a time of day, Celsius, before the weather. Cold Sweat sets its own (compat). */
    public interface DayCurve {
        double celsius(ServerLevel level, BlockPos pos, long dayTime);
    }

    private static DayCurve curve = (level, pos, dayTime) -> {
        double base = (level.getBiome(pos).value().getBaseTemperature() - 0.5) * 30.0;
        return base + 3.0 * Math.sin((dayTime % 24000L) / 24000.0 * Math.PI * 2);
    };

    private WeatherForecast() {}

    public static void use(DayCurve c) {
        curve = c;
    }

    /**
     * @param temp  air each hour from now (index 0 = now), Celsius
     * @param flags F_SNOW / F_BLIZZARD / F_NIGHT each hour
     * @param ticksToBlizzard ticks until the next blizzard starts (0 while one blows, -1 if none is due)
     * @param ticksToNight ticks until the next Frost Night starts (0 while it lasts, -1 if none)
     * @param dayTime time of day now (0..23999)
     */
    public record Forecast(double[] temp, int[] flags, long ticksToBlizzard, int blizzardLength, long ticksToNight, long dayTime) {}

    public static Forecast make(ServerLevel level, BlockPos pos, int hours) {
        MinecraftServer server = level.getServer();
        ServerLevel overworld = server.overworld();
        WorldDays data = WorldDays.get(server);
        long now = overworld.getGameTime();
        long dayTime = overworld.getDayTime() % 24000L;
        boolean overworldHere = level.dimension() == Level.OVERWORLD;

        // blizzard window
        long bStart = -1, bEnd = -1;
        if (data.blizzardActive()) {
            bStart = now;
            bEnd = now + data.blizzardTicks();
        } else if (data.nextBlizzardAt() >= 0 && data.epoch().ordinal() >= Config.BLIZZARD_MIN_EPOCH.get()) {
            bStart = Math.max(now, data.nextBlizzardAt());
            bEnd = bStart + data.nextBlizzardLength();
        }
        // Frost Night window: from the first dusk (12500) on its day to dawn
        long nStart = -1, nEnd = -1;
        if (data.nightActive()) {
            nStart = now;
            nEnd = data.nightEndTick();
        } else if (data.nextNightDay() >= 0 && FrostNight.interval(data.epoch()) > 0) {
            long tpd = Config.TICKS_PER_DAY.get();
            long untilDay = Math.max(0, data.nextNightDay() * tpd - onlineTicks(data, tpd));
            long t = now + untilDay;
            long dt = (dayTime + untilDay) % 24000L;
            long wait = dt >= 12500 && dt < 18000 ? 0 : (12500 - dt + 24000) % 24000L;
            nStart = t + wait;
            nEnd = nStart + (23500 - 12500);
        }
        // snowfall on the vanilla weather clock
        ServerLevelData weather = (ServerLevelData) overworld.getLevelData();
        long sStart, sEnd;
        if (overworld.isRaining()) {
            sStart = now;
            sEnd = now + Math.max(0, weather.getRainTime());
        } else {
            long wait = weather.getClearWeatherTime() > 0 ? weather.getClearWeatherTime() : weather.getRainTime();
            sStart = now + Math.max(0, wait);
            sEnd = sStart + 12000;
        }

        double align = OutsideTemperature.base(level, pos) - curve.celsius(level, pos, dayTime);
        double[] temp = new double[hours + 1];
        int[] flags = new int[hours + 1];
        for (int h = 0; h <= hours; h++) {
            long t = now + (long) h * HOUR;
            int f = 0;
            if (overworldHere && t >= bStart && t < bEnd) f |= F_BLIZZARD | F_SNOW;
            if (overworldHere && t >= nStart && t < nEnd) f |= F_NIGHT;
            if (overworldHere && t >= sStart && t < sEnd) f |= F_SNOW;
            double c = curve.celsius(level, pos, dayTime + (long) h * HOUR) + align;
            if ((f & F_BLIZZARD) != 0) c += FurnaceConfig.BLIZZARD_OUTSIDE.get();
            if ((f & F_NIGHT) != 0) c += FurnaceConfig.FROST_NIGHT_OUTSIDE.get();
            temp[h] = c;
            flags[h] = f;
        }
        long toBlizzard = bStart < 0 ? -1 : bStart - now;
        long toNight = nStart < 0 ? -1 : nStart - now;
        return new Forecast(temp, flags, toBlizzard, bStart < 0 ? 0 : (int) (bEnd - bStart), toNight, dayTime);
    }

    private static long onlineTicks(WorldDays data, long tpd) {
        return (long) (data.day() * tpd + data.dayProgress() * tpd);
    }
}
