package dev.frostbound.escalation.client.heating;

import java.util.ArrayList;
import java.util.List;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.furnace.UpgradeCost;
import dev.frostbound.escalation.greenhouse.ClimateControllerBlockEntity;
import dev.frostbound.escalation.greenhouse.ClimateMenu;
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
 * The climate controller window: the air of the greenhouse big with a trend arrow, four bars without words (closure,
 * light, humidity, growth), a map of the beds (growing, ripe, empty, dry, freezing), a thermometer, the upgrade
 * button. A red word only when something is wrong; numbers in tooltips.
 */
public class ClimateScreen extends AbstractContainerScreen<ClimateMenu> {
    private static final ResourceLocation TEXTURE = FrostEscalation.id("textures/gui/greenhouse.png");
    private static final int BTN_X = 36, BTN_Y = 93, BTN_W = 52, BTN_H = 13;
    private static final int[] BED = {0, 0xFF5E9E3A, 0xFFE2C04A, 0xFF5A4030, 0xFFB08A4A, 0xFF8FD0F2};
    private static final int D_TIER = 0, D_FLAGS = 1, D_AIR = 2, D_TREND = 3, D_CLOSURE = 4, D_LIGHT = 5, D_HUMID = 6, D_GROWTH = 7,
            D_CROPS = 8, D_OUT = 9, D_MAP = 10;

    public ClimateScreen(ClimateMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
        imageWidth = 176;
        imageHeight = 114;
        titleLabelX = 8;
        titleLabelY = 5;
    }

    private int data(int i) {
        return menu.get(i);
    }

    private int tier() {
        return Mth.clamp(data(D_TIER), 1, 3);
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
        int[] bars = {data(D_CLOSURE), data(D_LIGHT), data(D_HUMID), data(ClimateControllerBlockEntity.D_CONDITIONS)};
        int[] colours = {0xFFD9B26A, 0xFFF2D04A, 0xFF8FD0F2, 0xFF9CD67A};
        for (int k = 0; k < 4; k++) {
            int w = Math.round(62 * Mth.clamp(bars[k], 0, 100) / 100f);
            if (w > 0) g.fill(x + 22, y + 47 + k * 12, x + 22 + w, y + 51 + k * 12, colours[k]);
        }
        // humidity: the good band marked on its bar
        g.fill(x + 22 + 62 * 45 / 100, y + 46 + 24, x + 23 + 62 * 45 / 100, y + 52 + 24, 0xFFF0CF7E);
        g.fill(x + 22 + 62 * 85 / 100, y + 46 + 24, x + 23 + 62 * 85 / 100, y + 52 + 24, 0xFFF0CF7E);
        for (int i = 0; i < ClimateControllerBlockEntity.MAP; i++) {
            int bed = (data(D_MAP + i / 4) >> ((i % 4) * 3)) & 7;
            if (bed <= 0 || bed >= BED.length) continue;
            int col = i % 6, row = i / 6;
            int bx = x + 92 + col * 7 + (col >= 3 ? 1 : 0), by = y + 22 + row * 8;
            g.fill(bx, by, bx + 6, by + 7, BED[bed]);
            if (bed == ClimateControllerBlockEntity.BED_GROWING) {
                g.fill(bx + 2, by + 2, bx + 3, by + 3, 0xFF9CD67A);
                g.fill(bx + 3, by + 4, bx + 4, by + 5, 0xFF9CD67A);
            }
        }
        int air = data(D_AIR);
        double c = (air != ClimateControllerBlockEntity.NO_ROOM ? air : data(D_OUT)) / 10.0;
        HeatingGui.thermometer(g, x + 152, y + 21, y + 105, c);
        boolean last = tier() >= 3;
        boolean hover = !last && HeatingGui.inside(mouseX - x, mouseY - y, BTN_X, BTN_Y, BTN_W, BTN_H);
        g.blit(TEXTURE, x + BTN_X, y + BTN_Y, 0, last ? 234 : hover ? 221 : 208, BTN_W, BTN_H);
    }

    @Override
    protected void renderLabels(GuiGraphics g, int mouseX, int mouseY) {
        g.drawString(font, title, titleLabelX, titleLabelY, HeatingGui.BRASS_DARK, false);
        g.fill(146, 4, 168, 14, 0xFF3B2614);
        g.drawCenteredString(font, "T" + tier(), 157, 5, 0xF0CF7E);
        HeatingGui.bigNumber(g, font, 10, 19, data(D_AIR), data(D_TREND));
        // the warning goes under the big number, as in the boiler's window; the button below stays clear
        Component warning = warning(data(D_FLAGS));
        if (warning != null) g.drawString(font, warning, 10, 34, HeatingGui.RED, false);
        Component label = Component.translatable(tier() >= 3 ? "gui.frostescalation.heating.max_tier" : "gui.frostescalation.heating.upgrade");
        int lx = BTN_X + (BTN_W - font.width(label)) / 2;
        g.drawString(font, label, lx, BTN_Y + 3, tier() >= 3 ? 0x6E5A3E : HeatingGui.BRASS_DARK, false);
    }

    private static Component warning(int flags) {
        if ((flags & ClimateControllerBlockEntity.FLAG_ROOM) == 0) return Component.translatable("gui.frostescalation.greenhouse.open");
        if ((flags & ClimateControllerBlockEntity.FLAG_FROST) != 0) return Component.translatable("gui.frostescalation.greenhouse.frost");
        if ((flags & ClimateControllerBlockEntity.FLAG_COLD) != 0) return Component.translatable("gui.frostescalation.greenhouse.cold");
        if ((flags & ClimateControllerBlockEntity.FLAG_DARK) != 0) return Component.translatable("gui.frostescalation.greenhouse.dark");
        if ((flags & ClimateControllerBlockEntity.FLAG_DRY) != 0) return Component.translatable("gui.frostescalation.greenhouse.dry");
        if ((flags & ClimateControllerBlockEntity.FLAG_WET) != 0) return Component.translatable("gui.frostescalation.greenhouse.wet");
        return null;
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (button == 0 && tier() < 3 && HeatingGui.inside((int) mouseX - leftPos, (int) mouseY - topPos, BTN_X, BTN_Y, BTN_W, BTN_H)) {
            minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1.0f));
            minecraft.gameMode.handleInventoryButtonClick(menu.containerId, ClimateMenu.BUTTON_UPGRADE);
            return true;
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    private void tooltips(GuiGraphics g, int x, int y, int mouseX, int mouseY) {
        List<Component> lines = new ArrayList<>();
        if (HeatingGui.inside(x, y, 8, 19, 80, 24)) {
            int air = data(D_AIR);
            if (air != ClimateControllerBlockEntity.NO_ROOM) {
                lines.add(Component.translatable("gui.frostescalation.greenhouse.tip.air", HeatingGui.fmt(air / 10.0)).withStyle(ChatFormatting.WHITE));
            } else {
                lines.add(Component.translatable("gui.frostescalation.greenhouse.tip.open").withStyle(ChatFormatting.RED));
            }
            lines.add(Component.translatable("gui.frostescalation.greenhouse.tip.best").withStyle(ChatFormatting.GRAY));
        } else if (HeatingGui.inside(x, y, 8, 43, 80, 48)) {
            int k = (y - 43) / 12;
            String[] keys = {"closure", "light", "humidity", "growth"};
            int[] values = {data(D_CLOSURE), data(D_LIGHT), data(D_HUMID), data(D_GROWTH)};
            if (k >= 0 && k < 4) {
                lines.add(Component.translatable("gui.frostescalation.greenhouse.tip." + keys[k], values[k]).withStyle(ChatFormatting.WHITE));
                if (k == 2) lines.add(Component.translatable("gui.frostescalation.greenhouse.tip.humidity_hint").withStyle(ChatFormatting.GRAY));
                if (k == 3) lines.add(Component.translatable("gui.frostescalation.greenhouse.tip.crops", data(D_CROPS)).withStyle(ChatFormatting.GRAY));
            }
        } else if (HeatingGui.inside(x, y, 90, 20, 50, 77)) {
            lines.add(Component.translatable("gui.frostescalation.greenhouse.tip.map").withStyle(ChatFormatting.GRAY));
        } else if (tier() < 3 && HeatingGui.inside(x, y, BTN_X, BTN_Y, BTN_W, BTN_H)) {
            List<UpgradeCost> costs;
            try {
                costs = ClimateControllerBlockEntity.costFor(tier());
            } catch (IllegalStateException e) {
                costs = List.of();
            }
            HeatingGui.costs(lines, tier(), costs);
        }
        if (!lines.isEmpty()) g.renderComponentTooltip(font, lines, mouseX, mouseY);
    }
}
