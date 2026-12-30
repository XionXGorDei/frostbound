package dev.frostbound.escalation.furnace.compat;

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
import com.momosoftworks.coldsweat.util.entity.DummyPlayer;
import com.momosoftworks.coldsweat.util.world.WorldHelper;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.furnace.FurnaceConfig;
import dev.frostbound.escalation.furnace.FurnaceRooms;
import dev.frostbound.escalation.furnace.FurnaceWeather;
import dev.frostbound.escalation.furnace.OutsideTemperature;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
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
