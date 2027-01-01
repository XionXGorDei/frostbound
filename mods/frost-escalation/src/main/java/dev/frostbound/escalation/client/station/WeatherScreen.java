package dev.frostbound.escalation.client.station;

import java.util.ArrayList;
import java.util.List;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.client.ClientState;
import dev.frostbound.escalation.client.heating.HeatingGui;
import dev.frostbound.escalation.station.WeatherForecast;
import dev.frostbound.escalation.station.WeatherMenu;
import dev.frostbound.escalation.station.WeatherStationBlockEntity;
import dev.frostbound.escalation.weather.Wind;
import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Inventory;

/**
 * The weather station window: a strip of the coming 24 hours (day and night, snow, blizzards, the Frost Night), the
 * air as a curve under it, and at the bottom the air now, the wind on a compass and the two countdowns. Numbers of a
 * given hour in its tooltip.
 */
public class WeatherScreen extends AbstractContainerScreen<WeatherMenu> {
    private static final ResourceLocation TEXTURE = FrostEscalation.id("textures/gui/weather_station.png");
    private static final int STRIP_X = 16, STRIP_Y = 19, CELL = 6, GRAPH_Y = 36, GRAPH_H = 54;
    private static final int H = WeatherStationBlockEntity.HOURS;

    public WeatherScreen(WeatherMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
        imageWidth = 176;
        imageHeight = 124;
        titleLabelX = 8;
        titleLabelY = 5;
        inventoryLabelY = 10000;
    }

    private int data(int i) {
        return menu.get(i);
    }

    private double temp(int h) {
        return data(WeatherStationBlockEntity.D_HOURS + h) / 10.0;
    }

    private int flags(int h) {
        int v = data(WeatherStationBlockEntity.D_PACKED + h / 5);
        return (v >> ((h % 5) * 3)) & 7;
    }

    private long dayTime() {
        return data(WeatherStationBlockEntity.D_TIME) * 10L;
    }

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        super.render(g, mouseX, mouseY, partialTick);
        tooltips(g, mouseX - leftPos, mouseY - topPos, mouseX, mouseY);
    }

    @Override
    protected void renderBg(GuiGraphics g, float partialTick, int mouseX, int mouseY) {
        int x = leftPos, y = topPos;
        g.blit(TEXTURE, x, y, 0, 0, imageWidth, imageHeight);
        // the strip: one cell an hour, coloured by the time of day, marked by the weather
        for (int h = 0; h < H; h++) {
            int cx = x + STRIP_X + h * CELL, cy = y + STRIP_Y;
            long t = (dayTime() + h * 1000L) % 24000L;
            int sky = t < 11000 ? 0xFF3E6A9A : t < 13500 ? 0xFF6A4E7A : t < 22500 ? 0xFF1A2238 : 0xFF5A5E86;
            g.fill(cx, cy, cx + CELL, cy + 11, sky);
            int f = flags(h);
            if ((f & WeatherForecast.F_BLIZZARD) != 0) {
                g.fill(cx, cy, cx + CELL, cy + 11, 0xFFDCEBFA);
                for (int k = 0; k < 11; k++) g.fill(cx + (k + h) % CELL, cy + k, cx + (k + h) % CELL + 1, cy + k + 1, 0xFF7FA8D8);
            } else if ((f & WeatherForecast.F_SNOW) != 0) {
                for (int k = 0; k < 4; k++) g.fill(cx + (k * 2 + h) % CELL, cy + 2 + k * 2, cx + (k * 2 + h) % CELL + 1, cy + 3 + k * 2, 0xFFE6F2FF);
            }
            if ((f & WeatherForecast.F_NIGHT) != 0) g.fill(cx, cy, cx + CELL, cy + 3, 0xFFB070E8);
        }
        g.fill(x + STRIP_X, y + STRIP_Y - 1, x + STRIP_X + 1, y + STRIP_Y + 12, 0xFFF0CF7E);
        // the curve of the air
        double lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
        for (int h = 0; h <= H; h++) {
            lo = Math.min(lo, temp(h));
            hi = Math.max(hi, temp(h));
        }
        double span = Math.max(10, hi - lo + 4);
        double mid = (hi + lo) / 2;
        lo = mid - span / 2;
        final double low = lo;
        java.util.function.DoubleUnaryOperator yOf = c -> y + GRAPH_Y + GRAPH_H - 2 - (c - low) / span * (GRAPH_H - 4);
        if (0 > lo && 0 < lo + span) {
            int zy = (int) Math.round(yOf.applyAsDouble(0));
            for (int k = 0; k < 144; k += 4) g.fill(x + STRIP_X + k, zy, x + STRIP_X + k + 2, zy + 1, 0xFF4F7FA8);
        }
        int prevX = x + STRIP_X, prevY = (int) Math.round(yOf.applyAsDouble(temp(0)));
        for (int h = 1; h <= H; h++) {
            int nx = x + STRIP_X + h * CELL, ny = (int) Math.round(yOf.applyAsDouble(temp(h)));
            int colour = (flags(h) & WeatherForecast.F_BLIZZARD) != 0 ? 0xFFFFFFFF : temp(h) < -20 ? 0xFF8FD0F2 : temp(h) < 0 ? 0xFFBFE3FF : 0xFFF5C06A;
            for (int k = 0; k <= CELL; k++) {
                int px = prevX + k, py = prevY + (ny - prevY) * k / CELL;
                g.fill(px, py + 1, px + 1, y + GRAPH_Y + GRAPH_H, 0x30BFE3FF);
                g.fill(px, py, px + 1, py + 1, colour);
            }
            prevX = nx;
            prevY = ny;
        }
        // the wind on the compass (east right, south down)
        double time = minecraft.level == null ? 0 : minecraft.level.getGameTime() + partialTick;
        double a = Wind.angle(ClientState.day, time);
        double gust = Wind.gust(ClientState.day, time);
        int cx = x + 107, cy = y + 107;
        for (int k = -7; k <= 7; k++) {
            int px = cx + (int) Math.round(Math.cos(a) * k), py = cy + (int) Math.round(Math.sin(a) * k);
            g.fill(px, py, px + 1, py + 1, k > 4 ? 0xFFF0CF7E : 0xFFD9D2C2);
        }
        int tipX = cx + (int) Math.round(Math.cos(a) * 7), tipY = cy + (int) Math.round(Math.sin(a) * 7);
        g.fill(tipX - 1, tipY - 1, tipX + 2, tipY + 2, 0xFFF0CF7E);
        for (int k = 0; k < 3; k++) {
            boolean on = gust > k / 3.0;
            g.fill(x + 88 + k * 2, y + 112 - k * 3, x + 89 + k * 2, y + 116, on ? 0xFFD9D2C2 : 0xFF3D352E);
        }
    }

    @Override
    protected void renderLabels(GuiGraphics g, int mouseX, int mouseY) {
        g.drawString(font, title, titleLabelX, titleLabelY, 0x3B2614, false);
        HeatingGui.bigNumber(g, font, 12, 100, data(WeatherStationBlockEntity.D_TEMP), 0);
        int toBlizzard = data(WeatherStationBlockEntity.D_TO_BLIZZARD);
        String b = toBlizzard < 0 ? "—" : (flags(0) & WeatherForecast.F_BLIZZARD) != 0 ? "!" : hours(toBlizzard * 100L);
        g.drawString(font, b, 134, 99, (flags(0) & WeatherForecast.F_BLIZZARD) != 0 ? HeatingGui.RED : HeatingGui.TEXT, false);
        int toNight = data(WeatherStationBlockEntity.D_TO_NIGHT);
        String n = toNight < 0 ? "—" : (flags(0) & WeatherForecast.F_NIGHT) != 0 ? "!" : hours(toNight * 100L);
        g.drawString(font, n, 134, 111, (flags(0) & WeatherForecast.F_NIGHT) != 0 ? HeatingGui.RED : HeatingGui.TEXT, false);
    }

    /** "5ч" under two days, "3д" beyond. */
    private static String hours(long ticks) {
        long h = Math.round(ticks / 1000.0);
        return h < 48 ? Component.translatable("gui.frostescalation.weather.h", h).getString()
                : Component.translatable("gui.frostescalation.weather.d", Math.round(h / 24.0)).getString();
    }

    private static String dir(double a) {
        String[] names = {"e", "se", "s", "sw", "w", "nw", "n", "ne"};
        int i = (int) Math.floorMod(Math.round(a / (Math.PI / 4)), 8L);
        return Component.translatable("gui.frostescalation.weather.dir." + names[i]).getString();
    }

    private void tooltips(GuiGraphics g, int x, int y, int mouseX, int mouseY) {
        List<Component> lines = new ArrayList<>();
        if (HeatingGui.inside(x, y, STRIP_X, STRIP_Y, H * CELL, 11) || HeatingGui.inside(x, y, STRIP_X, GRAPH_Y, H * CELL + 1, GRAPH_H)) {
            int h = Mth.clamp((x - STRIP_X + CELL / 2) / CELL, 0, H);
            lines.add(h == 0 ? Component.translatable("gui.frostescalation.weather.tip.now", HeatingGui.fmt(temp(0))).withStyle(ChatFormatting.WHITE)
                    : Component.translatable("gui.frostescalation.weather.tip.hour", h, HeatingGui.fmt(temp(h))).withStyle(ChatFormatting.WHITE));
            int f = flags(h);
            if ((f & WeatherForecast.F_BLIZZARD) != 0) lines.add(Component.translatable("gui.frostescalation.weather.tip.blizzard").withStyle(ChatFormatting.AQUA));
            else if ((f & WeatherForecast.F_SNOW) != 0) lines.add(Component.translatable("gui.frostescalation.weather.tip.snow").withStyle(ChatFormatting.GRAY));
            if ((f & WeatherForecast.F_NIGHT) != 0) lines.add(Component.translatable("gui.frostescalation.weather.tip.night").withStyle(ChatFormatting.LIGHT_PURPLE));
        } else if (HeatingGui.inside(x, y, 96, 96, 23, 23) || HeatingGui.inside(x, y, 86, 100, 8, 18)) {
            double time = minecraft.level == null ? 0 : minecraft.level.getGameTime();
            lines.add(Component.translatable("gui.frostescalation.weather.tip.wind", dir(Wind.angle(ClientState.day, time))).withStyle(ChatFormatting.WHITE));
        } else if (HeatingGui.inside(x, y, 122, 96, 40, 11)) {
            int to = data(WeatherStationBlockEntity.D_TO_BLIZZARD), len = data(WeatherStationBlockEntity.D_BLIZZARD_LEN);
            if (to < 0) lines.add(Component.translatable("gui.frostescalation.weather.tip.no_blizzard").withStyle(ChatFormatting.GRAY));
            else if ((flags(0) & WeatherForecast.F_BLIZZARD) != 0) {
                lines.add(Component.translatable("gui.frostescalation.weather.tip.blizzard_now", Math.max(1, len * 100 / 1200)).withStyle(ChatFormatting.AQUA));
            } else {
                lines.add(Component.translatable("gui.frostescalation.weather.tip.blizzard_in", Math.max(1, Math.round(to / 10.0)),
                        Math.max(1, len * 100 / 1200)).withStyle(ChatFormatting.WHITE));
            }
        } else if (HeatingGui.inside(x, y, 122, 108, 40, 11)) {
            int to = data(WeatherStationBlockEntity.D_TO_NIGHT);
            lines.add(to < 0 ? Component.translatable("gui.frostescalation.weather.tip.no_night").withStyle(ChatFormatting.GRAY)
                    : (flags(0) & WeatherForecast.F_NIGHT) != 0 ? Component.translatable("gui.frostescalation.weather.tip.night_now").withStyle(ChatFormatting.LIGHT_PURPLE)
                    : Component.translatable("gui.frostescalation.weather.tip.night_in", Math.max(1, Math.round(to / 10.0))).withStyle(ChatFormatting.WHITE));
        } else if (HeatingGui.inside(x, y, 8, 96, 76, 22)) {
            lines.add(Component.translatable("gui.frostescalation.weather.tip.now", HeatingGui.fmt(temp(0))).withStyle(ChatFormatting.WHITE));
            lines.add(Component.translatable("gui.frostescalation.weather.tip.signal", data(WeatherStationBlockEntity.D_SIGNAL)).withStyle(ChatFormatting.GRAY));
        }
        if (!lines.isEmpty()) g.renderComponentTooltip(font, lines, mouseX, mouseY);
    }
}
