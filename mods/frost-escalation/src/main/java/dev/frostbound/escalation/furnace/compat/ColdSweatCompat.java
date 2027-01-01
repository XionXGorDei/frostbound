package dev.frostbound.escalation.furnace.compat;

import java.util.List;
import java.util.OptionalDouble;
import java.util.function.Function;

import com.momosoftworks.coldsweat.api.event.core.init.DefaultTempModifiersEvent;
import com.momosoftworks.coldsweat.api.event.core.registry.TempModifierRegisterEvent;
import com.momosoftworks.coldsweat.api.temperature.modifier.BiomeTempModifier;
import com.momosoftworks.coldsweat.api.temperature.modifier.BlockTempModifier;
import com.momosoftworks.coldsweat.api.temperature.modifier.TempModifier;
import com.momosoftworks.coldsweat.api.util.Temperature;
import com.momosoftworks.coldsweat.api.util.placement.Matcher;
import com.momosoftworks.coldsweat.api.util.placement.Mode;
import com.momosoftworks.coldsweat.api.util.placement.Order;
import com.momosoftworks.coldsweat.api.util.placement.Placement;
import com.momosoftworks.coldsweat.common.blockentity.HearthBlockEntity;
import com.momosoftworks.coldsweat.common.event.HearthSaveDataHandler;
import com.momosoftworks.coldsweat.util.entity.DummyPlayer;
import com.momosoftworks.coldsweat.util.world.WorldHelper;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.furnace.FurnaceConfig;
import dev.frostbound.escalation.furnace.FurnaceRooms;
import dev.frostbound.escalation.furnace.FurnaceWeather;
import dev.frostbound.escalation.furnace.OutsideTemperature;
import dev.frostbound.escalation.greenhouse.HearthWarmth;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.common.NeoForge;

/**
 * Cold Sweat sees the furnace: two temperature modifiers on every player.
 * <ul>
 * <li>frostescalation:frost_weather, right after the biome: under the open sky a blizzard (and a Frost Night) makes
 *     the air colder;</li>
 * <li>frostescalation:settlement_room, before the block temperatures: inside a heated room the air is the room's air
 *     (never colder than the world would be), and next to a burning furnace its body warms. Fires, lava and hearths
 *     still add on top.</li>
 * </ul>
 * Cold Sweat counts in its own units: 1 = 25 C, 0 = 0 C. Loaded only when Cold Sweat is installed.
 */
public final class ColdSweatCompat {
    private static final double C_PER_UNIT = 25.0;

    private ColdSweatCompat() {}

    public static void init() {
        NeoForge.EVENT_BUS.addListener(ColdSweatCompat::registerModifiers);
        NeoForge.EVENT_BUS.addListener(ColdSweatCompat::addDefaults);
        // the outside air of a room: Cold Sweat's own world temperature at a spot of open sky
        OutsideTemperature.use((level, pos) -> WorldHelper.getRoughTemperatureAt(level, pos) * C_PER_UNIT);
        // a greenhouse warmed by a hearth or boiler on hot fuel, before there is a settlement furnace
        HearthWarmth.use(ColdSweatCompat::hearthReaches, ColdSweatCompat::hearthsNear);
        // the weather station's forecast follows Cold Sweat's curve of the day
        dev.frostbound.escalation.station.WeatherForecast.use(ColdSweatCompat::dayCurve);
    }

    /** Cold Sweat's world air at a time of day: the biome's range blended by its time multiplier (cos between the
     *  hottest and the coldest time of its config), in Celsius. */
    private static double dayCurve(net.minecraft.server.level.ServerLevel level, BlockPos pos, long dayTime) {
        var range = WorldHelper.getBiomeTemperatureRange(level, level.getBiome(pos));
        double min = range.getFirst(), max = range.getSecond();
        long hot = com.momosoftworks.coldsweat.config.ConfigSettings.HOTTEST_TIME.get();
        long cold = com.momosoftworks.coldsweat.config.ConfigSettings.COLDEST_TIME.get();
        double m;
        if (hot == cold) {
            m = 0;
        } else {
            long hotToCold = Math.floorMod(cold - hot, 24000L);
            long since = Math.floorMod(dayTime - hot, 24000L);
            double angle = since <= hotToCold ? (double) since / hotToCold * Math.PI
                    : Math.PI + (double) (since - hotToCold) / (24000L - hotToCold) * Math.PI;
            m = Math.cos(angle);
        }
        return (min + (max - min) * (m + 1) / 2) * C_PER_UNIT;
    }

    private static String hearthsNear(Level level, List<BlockPos> cells) {
        ResourceLocation dimension = level.dimension().location();
        StringBuilder out = new StringBuilder();
        int known = 0;
        for (var entry : HearthSaveDataHandler.HEARTH_POSITIONS) {
            if (!entry.getSecond().equals(dimension)) continue;
            known++;
            BlockPos at = entry.getFirst();
            if (at.distSqr(cells.get(0)) > 96 * 96 || !(level.getBlockEntity(at) instanceof HearthBlockEntity hearth)) continue;
            out.append(String.format(java.util.Locale.ROOT, " [%s smokestack %b, hot fuel %d, burning %b, reaches %b]", at.toShortString(),
                    hearth.hasSmokestack(), hearth.getHotFuel(), hearth.isUsingHotFuel(), hearth.areaContainsPos(cells)));
        }
        return known + " known in this world" + (out.length() == 0 ? ", none within 96 blocks" : out.toString());
    }

    private static boolean hearthReaches(Level level, List<BlockPos> cells) {
        ResourceLocation dimension = level.dimension().location();
        BlockPos near = cells.get(0);
        for (var entry : HearthSaveDataHandler.HEARTH_POSITIONS) {
            BlockPos at = entry.getFirst();
            if (!entry.getSecond().equals(dimension) || at.distSqr(near) > 96 * 96 || !level.isLoaded(at)) continue;
            // an automatic hearth burns only while someone cold stands in it, so count one that is built (smokestack)
            // and has hot fuel; while it warms nobody else it burns that fuel at its own rate for the greenhouse
            if (level.getBlockEntity(at) instanceof HearthBlockEntity hearth && hearth.supportsHeating() && hearth.hasSmokestack()
                    && hearth.getHotFuel() > 0 && hearth.areaContainsPos(cells)) {
                if (!hearth.isUsingHotFuel() && level.random.nextInt(Math.max(1, hearth.getFuelDrainInterval())) < 20) {
                    hearth.drainHotFuel(1, true);
                }
                return true;
            }
        }
        return false;
    }

    private static void registerModifiers(TempModifierRegisterEvent event) {
        event.register(FrostEscalation.id("settlement_room"), RoomTempModifier::new);
        event.register(FrostEscalation.id("frost_weather"), FrostWeatherTempModifier::new);
    }

    private static void addDefaults(DefaultTempModifiersEvent event) {
        LivingEntity entity = event.getEntity();
        if (!(entity instanceof Player) || entity instanceof DummyPlayer) return;
        event.addModifier(Temperature.Trait.WORLD, new FrostWeatherTempModifier().tickRate(20),
                Placement.of(Mode.ADD_AFTER, Order.FIRST, m -> m instanceof BiomeTempModifier)
                        .noDuplicates(Matcher.SAME_CLASS).orElse(Placement.FIRST.noDuplicates(Matcher.SAME_CLASS)));
        event.addModifier(Temperature.Trait.WORLD, new RoomTempModifier().tickRate(10),
                Placement.of(Mode.ADD_BEFORE, Order.FIRST, m -> m instanceof BlockTempModifier)
                        .noDuplicates(Matcher.SAME_CLASS).orElse(Placement.LAST.noDuplicates(Matcher.SAME_CLASS)));
    }

    /**
     * Inside a heated room: the air of the room, if it is warmer than the world around. Close to a burning furnace,
     * room or no room, its body adds heat on top (up to a cap): in a hard frost it only takes the edge off.
     */
    public static class RoomTempModifier extends TempModifier {
        @Override
        protected Function<Double, Double> calculate(LivingEntity entity, Temperature.Trait trait) {
            if (entity.level().isClientSide) return t -> t;
            OptionalDouble room = FurnaceRooms.celsiusAt(entity.level(), entity.blockPosition());
            double radiant = FurnaceRooms.radiantAt(entity.level(), entity.position().add(0, 1, 0)) / C_PER_UNIT;
            if (room.isEmpty() && radiant <= 0) return t -> t;
            double air = room.isPresent() ? room.getAsDouble() / C_PER_UNIT : Double.NEGATIVE_INFINITY;
            double cap = FurnaceConfig.RADIANT_CAP.get() / C_PER_UNIT;
            return t -> {
                double v = Math.max(t, air);
                return radiant > 0 ? Math.min(v + radiant, Math.max(v, cap)) : v;
            };
        }
    }

    /** Under the open sky in a blizzard or a Frost Night: colder air. */
    public static class FrostWeatherTempModifier extends TempModifier {
        @Override
        protected Function<Double, Double> calculate(LivingEntity entity, Temperature.Trait trait) {
            if (!(entity instanceof ServerPlayer player)) return t -> t;
            double offset = FurnaceWeather.playerOffset(player) / C_PER_UNIT;
            return offset == 0 ? t -> t : t -> t + offset;
        }
    }
}
