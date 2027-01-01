package dev.frostbound.escalation.client.heating;

import java.util.List;
import java.util.Locale;

import dev.frostbound.escalation.heating.HeatSourceBlockEntity;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.util.Mth;

/** Drawing pieces shared by the boiler and reactor windows: numbers, the gauge needle, the radiator chips. */
public final class HeatingGui {
    public static final int TEXT = 0xF2E6CF, ORANGE = 0xF59A3A, RED = 0xF07A62, BLUE = 0x8FD0F2, BRASS_DARK = 0x3B2614;

    private HeatingGui() {}

    public static String signed(double c) {
        long r = Math.round(c);
        return (r > 0 ? "+" : r < 0 ? "−" : "") + Math.abs(r) + "°";
    }

    public static String fmt(double c) {
        return String.format(Locale.ROOT, "%+.1f", c);
    }

    public static boolean inside(int x, int y, int rx, int ry, int w, int h) {
        return x >= rx && x < rx + w && y >= ry && y < ry + h;
    }

    public static void bigNumber(GuiGraphics g, Font font, int x, int y, int tenths, int trend) {
        boolean has = tenths != HeatSourceBlockEntity.NO_ROOM;
        String big = has ? signed(tenths / 10.0) : "—";
        g.pose().pushPose();
        g.pose().translate(x, y, 0);
        g.pose().scale(2f, 2f, 1f);
        g.drawString(font, big, 0, 0, has && tenths >= 100 ? TEXT : BLUE, false);
        g.pose().popPose();
        if (has && trend != 0) g.drawString(font, trend > 0 ? "▲" : "▼", x + font.width(big) * 2 + 4, y + 4, trend > 0 ? ORANGE : BLUE, false);
    }

    /** A gauge needle from the centre of a dial: 0 at the lower left, 1 at the lower right, past that the red. */
    static void needle(GuiGraphics g, int cx, int cy, int r, double frac) {
        double a = Math.toRadians(225 - Mth.clamp(frac, 0, 1.15) * 270 / 1.0);
        double dx = Math.cos(a), dy = -Math.sin(a);
        for (int k = 0; k <= (r - 2) * 2; k++) {
            int px = cx + (int) Math.round(dx * k / 2.0), py = cy + (int) Math.round(dy * k / 2.0);
            g.fill(px, py, px + 1, py + 1, 0xFFB0301A);
        }
        g.fill(cx - 1, cy - 1, cx + 2, cy + 2, 0xFF3B2614);
    }

    /** Colour of a room by its air: warm orange, cool amber, cold blue, grey without a room. */
    static int roomColour(int tenths) {
        if (tenths == HeatSourceBlockEntity.NO_ROOM) return 0xFF6E6A64;
        double c = tenths / 10.0;
        return c >= 15 ? 0xFFF59A3A : c >= 10 ? 0xFFD9B26A : 0xFF7FC4F0;
    }

    /** A little house: roof, walls, a door. */
    static void house(GuiGraphics g, int x, int y, int colour) {
        g.fill(x + 4, y, x + 5, y + 1, colour);
        g.fill(x + 3, y + 1, x + 6, y + 2, colour);
        g.fill(x + 2, y + 2, x + 7, y + 3, colour);
        g.fill(x + 1, y + 3, x + 8, y + 4, colour);
        g.fill(x, y + 4, x + 9, y + 5, colour);
        g.fill(x + 1, y + 5, x + 2, y + 9, colour);
        g.fill(x + 7, y + 5, x + 8, y + 9, colour);
        g.fill(x + 1, y + 8, x + 8, y + 9, colour);
        g.fill(x + 3, y + 6, x + 5, y + 8, colour);
    }

    static void vbar(GuiGraphics g, int x, int y, int w, int h, double frac, int colour, int top) {
        int f = (int) Math.round(h * Mth.clamp(frac, 0, 1));
        if (f <= 0) return;
        g.fill(x, y + h - f, x + w, y + h, colour);
        g.fill(x, y + h - f, x + w, y + h - f + 1, top);
    }

    static void thermometer(GuiGraphics g, int x, int top, int bottom, double c) {
        double k = (Mth.clamp(c, -30, 40) + 30) / 70.0;
        int y = (int) Math.round(bottom - k * (bottom - top));
        boolean cold = c < 10;
        g.fill(x, y, x + 8, bottom, cold ? 0xFF7FC4F0 : 0xFFE8743A);
        g.fill(x + 1, y, x + 2, bottom, cold ? 0xFFB9E2F8 : 0xFFF6A066);
    }

    static Component chipTip(int index, int tenths) {
        return tenths == HeatSourceBlockEntity.NO_ROOM
                ? Component.translatable("gui.frostescalation.heating.tip.chip_none", index + 1).withStyle(ChatFormatting.GRAY)
                : Component.translatable("gui.frostescalation.heating.tip.chip", index + 1, fmt(tenths / 10.0)).withStyle(ChatFormatting.WHITE);
    }

    static void costs(List<Component> lines, int tier, List<dev.frostbound.escalation.furnace.UpgradeCost> costs) {
        lines.add(Component.translatable("gui.frostescalation.heating.tip.upgrade", tier + 1).withStyle(ChatFormatting.WHITE));
        var player = Minecraft.getInstance().player;
        for (var cost : costs) {
            boolean enough = player != null && (player.isCreative() || cost.available(player) >= cost.count());
            MutableComponent line = Component.literal(cost.count() + " × ").append(cost.name());
            lines.add(line.withStyle(enough ? ChatFormatting.GREEN : ChatFormatting.RED));
        }
    }

    /** Flags that make a red word in the window, most important first. */
    static Component warning(int flags) {
        if ((flags & HeatSourceBlockEntity.FLAG_NO_DRAFT) != 0) return Component.translatable("gui.frostescalation.heating.no_draft");
        if ((flags & HeatSourceBlockEntity.FLAG_NO_POWER) != 0) return Component.translatable("gui.frostescalation.heating.no_power");
        if ((flags & HeatSourceBlockEntity.FLAG_NO_LINKS) != 0) return Component.translatable("gui.frostescalation.heating.no_radiators");
        if ((flags & HeatSourceBlockEntity.FLAG_DRY) != 0) return Component.translatable("gui.frostescalation.heating.dry");
        return null;
    }
}
