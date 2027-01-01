package dev.frostbound.escalation.station;

import java.util.Locale;

import javax.annotation.Nullable;

import dev.frostbound.escalation.heating.FormedMachine;
import dev.frostbound.escalation.heating.MachineHeartBlock;
import dev.frostbound.escalation.world.WorldDays;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

/**
 * The weather station: every five seconds it makes the forecast for the coming day (WeatherForecast) for its
 * window and its comparator signal, and warns the players nearby once before each blizzard and the Frost Night.
 */
public class WeatherStationBlockEntity extends BlockEntity implements MenuProvider, FormedMachine {
    public static final int HOURS = 24;
    public static final int D_FLAGS = 0, D_TIME = 1, D_TEMP = 2, D_HOURS = 3, D_PACKED = D_HOURS + HOURS + 1,
            D_TO_BLIZZARD = D_PACKED + 5, D_BLIZZARD_LEN = D_TO_BLIZZARD + 1, D_TO_NIGHT = D_BLIZZARD_LEN + 1,
            D_SIGNAL = D_TO_NIGHT + 1, DATA_COUNT = D_SIGNAL + 1;

    private WeatherForecast.Forecast forecast;
    private int ticks, signal;
    private long warnedBlizzard = -1, warnedNight = -1;

    private final ContainerData data = new ContainerData() {
        @Override
        public int get(int i) {
            WeatherForecast.Forecast f = forecast;
            if (f == null) return i == D_TO_BLIZZARD || i == D_TO_NIGHT ? -1 : 0;
            if (i >= D_HOURS && i < D_HOURS + HOURS + 1) return (int) Math.round(f.temp()[i - D_HOURS] * 10);
            if (i >= D_PACKED && i < D_PACKED + 5) {
                int v = 0;
                for (int k = 0; k < 5; k++) {
                    int h = (i - D_PACKED) * 5 + k;
                    if (h <= HOURS) v |= (f.flags()[h] & 7) << (k * 3);
                }
                return v;
            }
            return switch (i) {
                case D_FLAGS -> f.flags()[0];
                case D_TIME -> (int) (f.dayTime() / 10);
                case D_TEMP -> (int) Math.round(f.temp()[0] * 10);
                case D_TO_BLIZZARD -> f.ticksToBlizzard() < 0 ? -1 : (int) Math.min(Short.MAX_VALUE, f.ticksToBlizzard() / 100);
                case D_BLIZZARD_LEN -> f.blizzardLength() / 100;
                case D_TO_NIGHT -> f.ticksToNight() < 0 ? -1 : (int) Math.min(Short.MAX_VALUE, f.ticksToNight() / 100);
                case D_SIGNAL -> signal;
                default -> 0;
            };
        }

        @Override
        public void set(int i, int value) {}

        @Override
        public int getCount() {
            return DATA_COUNT;
        }
    };

    public WeatherStationBlockEntity(BlockPos pos, BlockState state) {
        super(Stations.WEATHER_BE.get(), pos, state);
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, WeatherStationBlockEntity be) {
        if (!state.getValue(MachineHeartBlock.FORMED)) return;
        if (++be.ticks % 100 == 1) be.step((ServerLevel) level);
    }

    @Override
    public void onFormed() {
        if (level != null) level.setBlock(worldPosition, getBlockState().setValue(MachineHeartBlock.LIT, true), net.minecraft.world.level.block.Block.UPDATE_ALL);
    }

    private void step(ServerLevel level) {
        // formed and working: the screen and the mast lamp glow
        if (!getBlockState().getValue(MachineHeartBlock.LIT)) onFormed();
        forecast = WeatherForecast.make(level, worldPosition.above(5), HOURS);
        int old = signal;
        int ahead = StationConfig.WEATHER_WARN_AHEAD.get();
        int flags = forecast.flags()[0];
        if ((flags & (WeatherForecast.F_BLIZZARD | WeatherForecast.F_NIGHT)) != 0) signal = 15;
        else if (forecast.ticksToBlizzard() >= 0 && forecast.ticksToBlizzard() <= ahead && ahead > 0) {
            signal = 1 + (int) Math.round(14 * (1 - forecast.ticksToBlizzard() / (double) ahead));
        } else signal = 0;
        if (signal != old) level.updateNeighbourForOutputSignal(worldPosition, getBlockState().getBlock());

        // warnings, once each
        WorldDays days = WorldDays.get(level.getServer());
        if (forecast.ticksToBlizzard() > 0 && forecast.ticksToBlizzard() <= ahead && warnedBlizzard != days.nextBlizzardAt()) {
            warnedBlizzard = days.nextBlizzardAt();
            int hours = (int) Math.max(1, Math.round(forecast.ticksToBlizzard() / 1000.0));
            warn(level, Component.translatable("message.frostescalation.weather.blizzard_soon", hours).withStyle(ChatFormatting.AQUA));
            setChanged();
        }
        int nightAhead = StationConfig.WEATHER_NIGHT_AHEAD.get();
        if (forecast.ticksToNight() > 0 && forecast.ticksToNight() <= nightAhead && warnedNight != days.nextNightDay()) {
            warnedNight = days.nextNightDay();
            int hours = (int) Math.max(1, Math.round(forecast.ticksToNight() / 1000.0));
            warn(level, Component.translatable("message.frostescalation.weather.night_soon", hours).withStyle(ChatFormatting.LIGHT_PURPLE));
            setChanged();
        }
    }

    private void warn(ServerLevel level, Component message) {
        // a radio mast near the station carries its warnings as far as it reaches
        double r = Math.max(StationConfig.WEATHER_WARN_RADIUS.get(), RadioBlockEntity.rangeNear(level, worldPosition));
        for (ServerPlayer player : level.players()) {
            if (player.distanceToSqr(worldPosition.getX() + 0.5, worldPosition.getY(), worldPosition.getZ() + 0.5) > r * r) continue;
            player.displayClientMessage(message, false);
            player.playNotifySound(SoundEvents.BELL_BLOCK, SoundSource.BLOCKS, 0.8f, 1.2f);
        }
    }

    public int info(int index) {
        return data.get(index);
    }

    public int signal() {
        return signal;
    }

    public String summary() {
        if (forecast == null) return "no forecast yet";
        StringBuilder b = new StringBuilder(String.format(Locale.ROOT, "now %.1f C | signal %d | blizzard in %d t (%d t) | night in %d t |",
                forecast.temp()[0], signal, forecast.ticksToBlizzard(), forecast.blizzardLength(), forecast.ticksToNight()));
        for (int h = 0; h <= HOURS; h += 3) b.append(String.format(Locale.ROOT, " +%dh %.0f%s", h, forecast.temp()[h], flagsText(forecast.flags()[h])));
        return b.toString();
    }

    private static String flagsText(int f) {
        return ((f & WeatherForecast.F_BLIZZARD) != 0 ? "B" : (f & WeatherForecast.F_SNOW) != 0 ? "s" : "") + ((f & WeatherForecast.F_NIGHT) != 0 ? "N" : "");
    }

    @Override
    public void open(ServerPlayer player) {
        if (forecast == null && level instanceof ServerLevel server) step(server);
        player.openMenu(this, buf -> buf.writeBlockPos(worldPosition));
    }

    @Override
    public Component getDisplayName() {
        return Component.translatable("container.frostescalation.weather_station");
    }

    @Nullable
    @Override
    public AbstractContainerMenu createMenu(int id, Inventory inventory, Player player) {
        return new WeatherMenu(id, inventory, worldPosition, data);
    }

    @Override
    public AABB renderBox() {
        return new AABB(worldPosition).inflate(2, 0, 3).expandTowards(0, 6, 0);
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.putLong("WarnedBlizzard", warnedBlizzard);
        tag.putLong("WarnedNight", warnedNight);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        warnedBlizzard = tag.contains("WarnedBlizzard") ? tag.getLong("WarnedBlizzard") : -1;
        warnedNight = tag.contains("WarnedNight") ? tag.getLong("WarnedNight") : -1;
    }
}
