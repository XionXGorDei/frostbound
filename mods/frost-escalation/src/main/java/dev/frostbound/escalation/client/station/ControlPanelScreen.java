package dev.frostbound.escalation.client.station;

import java.util.ArrayList;
import java.util.List;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.client.heating.HeatingGui;
import dev.frostbound.escalation.station.ControlMenu;
import dev.frostbound.escalation.station.ControlPanelBlockEntity;
import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Inventory;

/**
 * The base control panel window: tabs (all, heat, food and water, weather and radio), the machines of the base as rows
 * (an icon, the name, a bar, how far and which way, a dot: green fine, amber watch, red trouble; trouble first), the
 * energy and the count of alerts on top. A click on a row shows the machine in the world.
 */
public class ControlPanelScreen extends AbstractContainerScreen<ControlMenu> {
    private static final ResourceLocation TEXTURE = FrostEscalation.id("textures/gui/control_panel.png");
    private static final int LIST_X = 8, LIST_Y = 31, ROW = 12, ROWS = 9;
    private static final int[] ALERT = {0xFF7FD36A, 0xFFF0C04A, 0xFFF07A62};
    private static final int[] ICON = {0xFFF59A3A, 0xFFE0A050, 0xFF8FD0F2, 0xFFD9B26A, 0xFF9CD67A, 0xFF7FB4F0, 0xFFDCEEFF, 0xFFE0573A,
            0xFFBFEFFC};
    private static final String[][] GLYPH = {
            {"..x..", ".xx..", ".xxx.", "xxxxx", ".xxx."}, {"xxxxx", "x...x", "xxxxx", "x.x.x", "xxxxx"}, {".xxx.", "x.x.x", "xxxxx", "x.x.x", ".xxx."},
            {"x.x.x", "x.x.x", "x.x.x", "x.x.x", "xxxxx"}, {"..x..", ".x.x.", "..x..", ".xxx.", "..x.."}, {"..x..", ".xxx.", "xxxxx", "xxxxx", ".xxx."},
            {".xx..", "xxxx.", "xxxxx", ".x.x.", "x.x.."}, {"x.x.x", ".xxx.", "..x..", "..x..", ".x.x."}, {"x.x.x", ".xxx.", "xx.xx", ".xxx.", "x.x.x"}};
    private int tab, scroll;

    public ControlPanelScreen(ControlMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
        imageWidth = 206;
        imageHeight = 158;
        titleLabelX = 8;
        titleLabelY = 5;
        inventoryLabelY = 10000;
    }

    private int data(int i) {
        return menu.get(i);
    }

    private int field(int k, int f) {
        return data(ControlPanelBlockEntity.D_ENTRIES + k * ControlPanelBlockEntity.PER + f);
    }

    private int type(int k) {
        return field(k, 0) & 15;
    }

    private int alert(int k) {
        return Mth.clamp((field(k, 0) >> 4) & 3, 0, 2);
    }

    /** Indices of the entries the current tab shows. */
    private List<Integer> shown() {
        List<Integer> list = new ArrayList<>();
        int n = Math.min(ControlPanelBlockEntity.MAX, data(ControlPanelBlockEntity.D_COUNT));
        for (int k = 0; k < n; k++) {
            if (tab == 0 || ControlPanelBlockEntity.group(type(k)) == tab - 1) list.add(k);
        }
        return list;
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
        // tabs: the selected one lit; icons: a dot grid for all, then one glyph per group
        int[][] tabIcons = {{-1}, {0}, {4}, {6}};
        for (int k = 0; k < 4; k++) {
            int tx = x + 8 + 18 * k, ty = y + 17;
            if (k == tab) g.fill(tx + 1, ty + 1, tx + 15, ty + 12, 0xFF3A322B);
            if (k == 0) {
                for (int i = 0; i < 3; i++) for (int j = 0; j < 2; j++) g.fill(tx + 4 + i * 3, ty + 4 + j * 3, tx + 6 + i * 3, ty + 6 + j * 3, 0xFFD9D2C2);
            } else {
                glyph(g, tx + 5, ty + 3, tabIcons[k][0]);
            }
        }
        // energy
        int e = Mth.clamp(data(ControlPanelBlockEntity.D_ENERGY), 0, 100);
        if (e > 0) g.fill(x + 138, y + 20, x + 138 + 60 * e / 100, y + 26, 0xFF4FB6E8);
        // rows
        List<Integer> list = shown();
        scroll = Mth.clamp(scroll, 0, Math.max(0, list.size() - ROWS));
        for (int r = 0; r < ROWS && scroll + r < list.size(); r++) {
            int k = list.get(scroll + r);
            int ry = y + LIST_Y + r * ROW;
            if (HeatingGui.inside(mouseX - x, mouseY - y, LIST_X, LIST_Y + r * ROW, 182, ROW)) g.fill(x + 9, ry + 1, x + 190, ry + ROW, 0xFF2A2420);
            glyph(g, x + 11, ry + 3, type(k));
            int value = Mth.clamp(field(k, 3), 0, 100);
            g.fill(x + 98, ry + 4, x + 140, ry + 8, 0xFF15110F);
            if (value > 0) g.fill(x + 98, ry + 4, x + 98 + 42 * value / 100, ry + 8, ALERT[alert(k)]);
            int a = alert(k);
            g.fill(x + 184, ry + 4, x + 188, ry + 8, ALERT[a]);
        }
        // scroll thumb
        if (list.size() > ROWS) {
            int h = Math.max(8, 119 * ROWS / list.size());
            int top = y + LIST_Y + (119 - h) * scroll / Math.max(1, list.size() - ROWS);
            g.fill(x + 193, top, x + 198, top + h, 0xFF8E877C);
        }
    }

    private static void glyph(GuiGraphics g, int x, int y, int type) {
        if (type < 0 || type >= GLYPH.length) return;
        String[] rows = GLYPH[type];
        for (int j = 0; j < rows.length; j++) {
            for (int i = 0; i < rows[j].length(); i++) {
                if (rows[j].charAt(i) == 'x') g.fill(x + i, y + j, x + i + 1, y + j + 1, ICON[type]);
            }
        }
    }

    @Override
    protected void renderLabels(GuiGraphics g, int mouseX, int mouseY) {
        g.drawString(font, title, titleLabelX, titleLabelY, 0x3B2614, false);
        int alerts = data(ControlPanelBlockEntity.D_ALERTS);
        if (alerts > 0) {
            String n = String.valueOf(alerts);
            g.drawString(font, n, 126 - font.width(n), 19, HeatingGui.RED, false);
        }
        if (data(ControlPanelBlockEntity.D_POWERED) == 0) {
            g.drawString(font, Component.translatable("gui.frostescalation.panel.no_power"), 14, 36, HeatingGui.RED, false);
            return;
        }
        List<Integer> list = shown();
        if (list.isEmpty()) {
            g.drawString(font, Component.translatable("gui.frostescalation.panel.empty"), 14, 36, 0x8E877C, false);
            return;
        }
        for (int r = 0; r < ROWS && scroll + r < list.size(); r++) {
            int k = list.get(scroll + r);
            int ry = LIST_Y + r * ROW + 2;
            Component name = Component.translatable("gui.frostescalation.panel.type." + type(k));
            g.drawString(font, font.plainSubstrByWidth(name.getString(), 74), 20, ry, HeatingGui.TEXT, false);
            int dx = field(k, 1), dz = field(k, 2);
            int dist = (int) Math.round(Math.sqrt((double) dx * dx + (double) dz * dz));
            String where = Component.translatable("gui.frostescalation.panel.m", dist).getString() + " " + arrow(dx, dz);
            g.drawString(font, where, 180 - font.width(where), ry, 0xB0A898, false);
        }
    }

    private static String arrow(int dx, int dz) {
        if (dx == 0 && dz == 0) return "•";
        String[] a = {"→", "↘", "↓", "↙", "←", "↖", "↑", "↗"};
        return a[(int) Math.floorMod(Math.round(Math.atan2(dz, dx) / (Math.PI / 4)), 8L)];
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        int mx = (int) mouseX - leftPos, my = (int) mouseY - topPos;
        if (button == 0) {
            for (int k = 0; k < 4; k++) {
                if (HeatingGui.inside(mx, my, 8 + 18 * k, 17, 16, 12)) {
                    tab = k;
                    scroll = 0;
                    minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1.0f));
                    return true;
                }
            }
            List<Integer> list = shown();
            if (HeatingGui.inside(mx, my, LIST_X, LIST_Y, 182, ROWS * ROW)) {
                int r = (my - LIST_Y) / ROW;
                if (scroll + r < list.size()) {
                    minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1.0f));
                    minecraft.gameMode.handleInventoryButtonClick(menu.containerId, ControlMenu.BUTTON_SHOW + list.get(scroll + r));
                    return true;
                }
            }
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        scroll = Mth.clamp(scroll - (int) Math.signum(scrollY), 0, Math.max(0, shown().size() - ROWS));
        return true;
    }

    private void tooltips(GuiGraphics g, int x, int y, int mouseX, int mouseY) {
        List<Component> lines = new ArrayList<>();
        String[] tabs = {"all", "heat", "life", "info"};
        for (int k = 0; k < 4; k++) {
            if (HeatingGui.inside(x, y, 8 + 18 * k, 17, 16, 12)) lines.add(Component.translatable("gui.frostescalation.panel.tab." + tabs[k]));
        }
        if (HeatingGui.inside(x, y, 138, 18, 60, 10)) {
            lines.add(Component.translatable("gui.frostescalation.panel.energy", data(ControlPanelBlockEntity.D_ENERGY)));
            lines.add(Component.translatable("gui.frostescalation.panel.alerts", data(ControlPanelBlockEntity.D_ALERTS)).withStyle(ChatFormatting.GRAY));
        }
        List<Integer> list = shown();
        if (lines.isEmpty() && HeatingGui.inside(x, y, LIST_X, LIST_Y, 182, ROWS * ROW)) {
            int r = (y - LIST_Y) / ROW;
            if (scroll + r < list.size()) {
                int k = list.get(scroll + r);
                int value = field(k, 3), extra = field(k, 4);
                lines.add(Component.translatable("gui.frostescalation.panel.type." + type(k)).withStyle(ChatFormatting.WHITE));
                Component detail = switch (type(k)) {
                    case ControlPanelBlockEntity.T_FURNACE, ControlPanelBlockEntity.T_RADIATOR -> extra == Short.MIN_VALUE
                            ? Component.translatable("gui.frostescalation.panel.tip.no_room")
                            : Component.translatable("gui.frostescalation.panel.tip.room", HeatingGui.fmt(extra / 10.0));
                    case ControlPanelBlockEntity.T_BOILER, ControlPanelBlockEntity.T_REACTOR -> Component.translatable("gui.frostescalation.panel.tip.fuel", value, extra);
                    case ControlPanelBlockEntity.T_GREENHOUSE -> Component.translatable("gui.frostescalation.panel.tip.growth", value, HeatingGui.fmt(extra / 10.0));
                    case ControlPanelBlockEntity.T_MELTER -> Component.translatable("gui.frostescalation.panel.tip.water", value, HeatingGui.fmt(extra / 10.0));
                    case ControlPanelBlockEntity.T_WEATHER -> extra < 0 ? Component.translatable("gui.frostescalation.panel.tip.no_blizzard")
                            : Component.translatable("gui.frostescalation.panel.tip.blizzard", Math.max(1, Math.round(extra / 10.0)));
                    case ControlPanelBlockEntity.T_RADIO -> Component.translatable("gui.frostescalation.panel.tip.radio", value, extra);
                    default -> Component.translatable("gui.frostescalation.panel.tip.nitrogen", value);
                };
                lines.add(detail.copy().withStyle(alert(k) == 2 ? ChatFormatting.RED : alert(k) == 1 ? ChatFormatting.GOLD : ChatFormatting.GRAY));
                lines.add(Component.translatable("gui.frostescalation.panel.tip.show").withStyle(ChatFormatting.DARK_GRAY));
            }
        }
        if (!lines.isEmpty()) g.renderComponentTooltip(font, lines, mouseX, mouseY);
    }
}
