package dev.frostbound.escalation.client.station;

import java.util.ArrayList;
import java.util.List;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.client.heating.HeatingGui;
import dev.frostbound.escalation.station.RadioBlockEntity;
import dev.frostbound.escalation.station.RadioMenu;
import net.minecraft.ChatFormatting;
import net.minecraft.Util;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.player.Inventory;

/**
 * The radio station window: a round radar scope with the ruins the last scan found (north up, colour by tier, found
 * ones dim; click one to choose it), the chosen ruin in the box on the right, and three buttons: scan, map (a sheet of
 * paper), caravan (emeralds, once a week).
 */
public class RadioScreen extends AbstractContainerScreen<RadioMenu> {
    private static final ResourceLocation TEXTURE = FrostEscalation.id("textures/gui/radio_station.png");
    private static final int CX = 52, CY = 64, R = 40, BTN_X = 100, BTN_W = 68, BTN_H = 13;
    private static final int[] BTN_Y = {62, 78, 94};
    private static final int[] TIER = {0xFF7FD36A, 0xFF7FD36A, 0xFFF0C04A, 0xFFF07A62};

    public RadioScreen(RadioMenu menu, Inventory inventory, Component title) {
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

    private boolean flag(int f) {
        return (data(RadioBlockEntity.D_FLAGS) & f) != 0;
    }

    private int count() {
        return Math.min(RadioBlockEntity.MAX_RUINS, data(RadioBlockEntity.D_COUNT));
    }

    private int range() {
        return Math.max(16, data(RadioBlockEntity.D_RANGE) * 16);
    }

    private int dx(int k) {
        return data(RadioBlockEntity.D_RUINS + k * 3) * 8;
    }

    private int dz(int k) {
        return data(RadioBlockEntity.D_RUINS + k * 3 + 1) * 8;
    }

    private int packed(int k) {
        return data(RadioBlockEntity.D_RUINS + k * 3 + 2);
    }

    private int blipX(int k) {
        return CX + (int) Math.round(Math.max(-1, Math.min(1, dx(k) / (double) range())) * (R - 3));
    }

    private int blipY(int k) {
        return CY + (int) Math.round(Math.max(-1, Math.min(1, dz(k) / (double) range())) * (R - 3));
    }

    private boolean enabled(int button) {
        if (flag(RadioBlockEntity.FLAG_NO_ANTENNA)) return false;
        return switch (button) {
            case 0 -> !flag(RadioBlockEntity.FLAG_SCANNING);
            case 1 -> data(RadioBlockEntity.D_SELECTED) >= 0 && count() > 0;
            default -> flag(RadioBlockEntity.FLAG_CARAVAN_READY);
        };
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
        // the sweep: a bright line with a fading trail, turning once every four seconds
        double a = (Util.getMillis() % 4000L) / 4000.0 * Math.PI * 2 - Math.PI / 2;
        for (int t = 0; t < 14; t++) {
            double at = a - t * 0.045;
            int alpha = (int) (180 * (1 - t / 14.0));
            int colour = (alpha << 24) | 0x4FE08A;
            for (int k = 2; k < R; k++) {
                int px = x + CX + (int) Math.round(Math.cos(at) * k), py = y + CY + (int) Math.round(Math.sin(at) * k);
                g.fill(px, py, px + 1, py + 1, colour);
            }
        }
        // the ruins
        int sel = data(RadioBlockEntity.D_SELECTED);
        for (int k = 0; k < count(); k++) {
            int bx = x + blipX(k), by = y + blipY(k);
            int tier = Math.min(3, (packed(k) >> 4) & 3);
            boolean found = (packed(k) & 64) != 0;
            int c = TIER[tier];
            if (found) c = (c & 0x00FFFFFF) | 0x80000000;
            g.fill(bx - 1, by - 1, bx + 2, by + 2, c);
            if (k == sel && (Util.getMillis() / 400) % 2 == 0) {
                g.fill(bx - 3, by - 3, bx + 4, by - 2, 0xFFF0CF7E);
                g.fill(bx - 3, by + 3, bx + 4, by + 4, 0xFFF0CF7E);
                g.fill(bx - 3, by - 3, bx - 2, by + 4, 0xFFF0CF7E);
                g.fill(bx + 3, by - 3, bx + 4, by + 4, 0xFFF0CF7E);
            }
        }
        // buttons: normal, hover, disabled sprites; the scan button fills while scanning, the caravan one shows its wait
        for (int b = 0; b < 3; b++) {
            boolean on = enabled(b);
            boolean hover = on && HeatingGui.inside(mouseX - x, mouseY - y, BTN_X, BTN_Y[b], BTN_W, BTN_H);
            g.blit(TEXTURE, x + BTN_X, y + BTN_Y[b], 0, on ? (hover ? 143 : 130) : 156, BTN_W, BTN_H);
        }
        if (flag(RadioBlockEntity.FLAG_SCANNING)) {
            int w = (BTN_W - 4) * Math.max(0, Math.min(100, data(RadioBlockEntity.D_SCAN))) / 100;
            g.fill(x + BTN_X + 2, y + BTN_Y[0] + 10, x + BTN_X + 2 + w, y + BTN_Y[0] + 11, 0xFF4FE08A);
        }
    }

    @Override
    protected void renderLabels(GuiGraphics g, int mouseX, int mouseY) {
        g.drawString(font, title, titleLabelX, titleLabelY, 0x3B2614, false);
        // the box: range, then the chosen ruin
        g.drawString(font, Component.translatable("gui.frostescalation.radio.range", range()), 112, 21, HeatingGui.TEXT, false);
        if (flag(RadioBlockEntity.FLAG_NO_ANTENNA)) {
            g.drawString(font, Component.translatable("gui.frostescalation.radio.no_antenna"), 104, 34, HeatingGui.RED, false);
        } else {
            int sel = data(RadioBlockEntity.D_SELECTED);
            if (sel >= 0 && sel < count()) {
                int kind = packed(sel) & 15, tier = Math.min(3, (packed(sel) >> 4) & 3);
                String name = kind < RadioBlockEntity.KINDS.length ? RadioBlockEntity.KINDS[kind] : "?";
                Component line = Component.translatable("ruin.frostescalation." + name);
                g.drawString(font, font.plainSubstrByWidth(line.getString(), 62), 104, 32, TIER[tier], false);
                int dist = (int) Math.round(Math.sqrt((double) dx(sel) * dx(sel) + (double) dz(sel) * dz(sel)));
                g.drawString(font, Component.translatable("gui.frostescalation.radio.dist", dist, arrow(dx(sel), dz(sel))), 104, 43,
                        HeatingGui.TEXT, false);
                if ((packed(sel) & 64) != 0) g.drawString(font, "✓", 160, 43, 0x9CD67A, false);
            } else {
                g.drawString(font, Component.translatable(flag(RadioBlockEntity.FLAG_SCANNING) ? "gui.frostescalation.radio.scanning"
                        : "gui.frostescalation.radio.nothing"), 104, 36, 0x8E877C, false);
            }
        }
        String[] labels = {"gui.frostescalation.radio.scan", "gui.frostescalation.radio.map", "gui.frostescalation.radio.caravan"};
        for (int b = 0; b < 3; b++) {
            Component label = Component.translatable(labels[b]);
            if (b == 2 && !flag(RadioBlockEntity.FLAG_CARAVAN_READY) && !flag(RadioBlockEntity.FLAG_NO_ANTENNA)) {
                label = Component.translatable("gui.frostescalation.radio.caravan_wait", data(RadioBlockEntity.D_CARAVAN));
            }
            int lx = BTN_X + (BTN_W - font.width(label)) / 2;
            g.drawString(font, label, lx, BTN_Y[b] + 3, enabled(b) ? 0x3B2614 : 0x6E5A3E, false);
        }
    }

    /** An arrow pointing where the ruin lies, north up. */
    private static String arrow(int dx, int dz) {
        String[] a = {"→", "↘", "↓", "↙", "←", "↖", "↑", "↗"};
        int i = (int) Math.floorMod(Math.round(Math.atan2(dz, dx) / (Math.PI / 4)), 8L);
        return a[i];
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        int mx = (int) mouseX - leftPos, my = (int) mouseY - topPos;
        if (button == 0) {
            for (int b = 0; b < 3; b++) {
                if (enabled(b) && HeatingGui.inside(mx, my, BTN_X, BTN_Y[b], BTN_W, BTN_H)) {
                    click(b);
                    return true;
                }
            }
            int best = -1, bestD = 36;
            for (int k = 0; k < count(); k++) {
                int d = (blipX(k) - mx) * (blipX(k) - mx) + (blipY(k) - my) * (blipY(k) - my);
                if (d < bestD) {
                    bestD = d;
                    best = k;
                }
            }
            if (best >= 0) {
                click(RadioBlockEntity.BUTTON_SELECT + best);
                return true;
            }
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    private void click(int id) {
        minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1.0f));
        minecraft.gameMode.handleInventoryButtonClick(menu.containerId, id);
    }

    private void tooltips(GuiGraphics g, int x, int y, int mouseX, int mouseY) {
        List<Component> lines = new ArrayList<>();
        for (int k = 0; k < count(); k++) {
            if (Math.abs(blipX(k) - x) <= 2 && Math.abs(blipY(k) - y) <= 2) {
                int kind = packed(k) & 15, tier = Math.min(3, (packed(k) >> 4) & 3);
                lines.add(Component.translatable("ruin.frostescalation." + (kind < RadioBlockEntity.KINDS.length ? RadioBlockEntity.KINDS[kind] : "?"))
                        .withStyle(ChatFormatting.WHITE));
                lines.add(Component.translatable("ruin.frostescalation.tier" + Math.max(1, tier)).withStyle(ChatFormatting.GRAY));
                if ((packed(k) & 64) != 0) lines.add(Component.translatable("gui.frostescalation.radio.found").withStyle(ChatFormatting.GREEN));
                break;
            }
        }
        if (lines.isEmpty()) {
            if (HeatingGui.inside(x, y, BTN_X, BTN_Y[0], BTN_W, BTN_H)) {
                lines.add(Component.translatable("gui.frostescalation.radio.tip.scan").withStyle(ChatFormatting.GRAY));
            } else if (HeatingGui.inside(x, y, BTN_X, BTN_Y[1], BTN_W, BTN_H)) {
                lines.add(Component.translatable("gui.frostescalation.radio.tip.map").withStyle(ChatFormatting.GRAY));
            } else if (HeatingGui.inside(x, y, BTN_X, BTN_Y[2], BTN_W, BTN_H)) {
                lines.add(Component.translatable("gui.frostescalation.radio.tip.caravan").withStyle(ChatFormatting.GRAY));
            } else if (HeatingGui.inside(x, y, 100, 18, 68, 12)) {
                lines.add(Component.translatable("gui.frostescalation.radio.tip.range", data(RadioBlockEntity.D_SECTIONS)).withStyle(ChatFormatting.GRAY));
            }
        }
        if (!lines.isEmpty()) g.renderComponentTooltip(font, lines, mouseX, mouseY);
    }
}
