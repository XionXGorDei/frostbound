package dev.frostbound.escalation.client.heating;

import java.util.ArrayList;
import java.util.List;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.furnace.UpgradeCost;
import dev.frostbound.escalation.heating.HeatSourceBlockEntity;
import dev.frostbound.escalation.heating.HeatingConfig;
import dev.frostbound.escalation.heating.ReactorMenu;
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
 * The reactor window, no slots: energy, nitrogen and the core on the left, the coldest room on its main big, a square
 * per radiator (up to 24, coloured by the air of its room), the pressure gauge, the upgrade button.
 */
public class ReactorScreen extends AbstractContainerScreen<ReactorMenu> {
    private static final ResourceLocation TEXTURE = FrostEscalation.id("textures/gui/reactor.png");
    private static final int BTN_X = 40, BTN_Y = 87, BTN_W = 102, BTN_H = 13;

    public ReactorScreen(ReactorMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
        imageWidth = 176;
        imageHeight = 110;
        titleLabelX = 8;
        titleLabelY = 5;
    }

    private int data(int i) {
        return menu.get(i);
    }

    private int tier() {
        return Mth.clamp(data(HeatSourceBlockEntity.D_TIER), 1, 3);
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
        HeatingGui.vbar(g, x + 9, y + 30, 7, 66, data(HeatSourceBlockEntity.D_EXTRA) / 100.0, 0xFFD83A2A, 0xFFFF7A5A);
        HeatingGui.vbar(g, x + 19, y + 30, 7, 66, data(HeatSourceBlockEntity.D_EXTRA + 1) / 100.0, 0xFF4AB6E8, 0xFFBFEFFC);
        HeatingGui.vbar(g, x + 29, y + 30, 4, 66, data(HeatSourceBlockEntity.D_CORE) / 100.0, 0xFFF59A3A, 0xFFFFE08A);
        int links = data(HeatSourceBlockEntity.D_LINKS);
        for (int k = 0; k < HeatSourceBlockEntity.CHIPS && k < links; k++) {
            int cx = x + 40 + (k % 8) * 13, cy = y + 52 + (k / 8) * 11;
            int t = data(HeatSourceBlockEntity.D_CHIPS + k);
            g.fill(cx + 2, cy + 2, cx + 10, cy + 8, HeatingGui.roomColour(t));
            g.fill(cx + 2, cy + 2, cx + 10, cy + 3, 0x40FFFFFF);
        }
        HeatingGui.needle(g, x + 156, y + 32, 9, data(HeatSourceBlockEntity.D_LOAD) / 100.0);
        boolean last = tier() >= 3;
        boolean hover = !last && HeatingGui.inside(mouseX - x, mouseY - y, BTN_X, BTN_Y, BTN_W, BTN_H);
        g.blit(TEXTURE, x + BTN_X, y + BTN_Y, 0, last ? 234 : hover ? 221 : 208, BTN_W, BTN_H);
    }

    @Override
    protected void renderLabels(GuiGraphics g, int mouseX, int mouseY) {
        g.drawString(font, title, titleLabelX, titleLabelY, HeatingGui.BRASS_DARK, false);
        g.fill(146, 4, 168, 14, 0xFF3B2614);
        g.drawCenteredString(font, "T" + tier(), 157, 5, 0xF0CF7E);
        HeatingGui.bigNumber(g, font, 40, 21, data(HeatSourceBlockEntity.D_AIR), 0);
        Component warning = HeatingGui.warning(data(HeatSourceBlockEntity.D_FLAGS));
        if (warning != null) g.drawString(font, warning, 40, 39, HeatingGui.RED, false);
        Component label = Component.translatable(tier() >= 3 ? "gui.frostescalation.heating.max_tier" : "gui.frostescalation.heating.upgrade");
        g.drawString(font, label, BTN_X + (BTN_W - font.width(label)) / 2, BTN_Y + 3, tier() >= 3 ? 0x6E5A3E : HeatingGui.BRASS_DARK, false);
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (button == 0 && tier() < 3 && HeatingGui.inside((int) mouseX - leftPos, (int) mouseY - topPos, BTN_X, BTN_Y, BTN_W, BTN_H)) {
            minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1.0f));
            minecraft.gameMode.handleInventoryButtonClick(menu.containerId, ReactorMenu.BUTTON_UPGRADE);
            return true;
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    private void tooltips(GuiGraphics g, int x, int y, int mouseX, int mouseY) {
        List<Component> lines = new ArrayList<>();
        int flags = data(HeatSourceBlockEntity.D_FLAGS);
        if (HeatingGui.inside(x, y, 40, 19, 100, 28)) {
            int air = data(HeatSourceBlockEntity.D_AIR);
            if (air != HeatSourceBlockEntity.NO_ROOM) {
                lines.add(Component.translatable("gui.frostescalation.heating.tip.coldest", HeatingGui.fmt(air / 10.0)).withStyle(ChatFormatting.WHITE));
            }
            lines.add(Component.translatable("gui.frostescalation.heating.tip.outside", HeatingGui.fmt(data(HeatSourceBlockEntity.D_OUT) / 10.0))
                    .withStyle(ChatFormatting.GRAY));
        } else if (HeatingGui.inside(x, y, 8, 19, 9, 78)) {
            lines.add(Component.translatable("gui.frostescalation.heating.tip.energy", data(HeatSourceBlockEntity.D_EXTRA)).withStyle(ChatFormatting.WHITE));
        } else if (HeatingGui.inside(x, y, 18, 19, 9, 78)) {
            lines.add(Component.translatable("gui.frostescalation.heating.tip.nitrogen", data(HeatSourceBlockEntity.D_EXTRA + 1)).withStyle(ChatFormatting.WHITE));
            if ((flags & HeatSourceBlockEntity.FLAG_DRY) != 0) {
                lines.add(Component.translatable("gui.frostescalation.heating.tip.dry").withStyle(ChatFormatting.AQUA));
            }
        } else if (HeatingGui.inside(x, y, 28, 29, 6, 68)) {
            lines.add(Component.translatable("gui.frostescalation.heating.tip.core", data(HeatSourceBlockEntity.D_CORE)).withStyle(ChatFormatting.WHITE));
        } else if (HeatingGui.inside(x, y, 40, 52, 104, 33)) {
            int k = ((x - 40) / 13) + ((y - 52) / 11) * 8;
            if (k < data(HeatSourceBlockEntity.D_LINKS)) lines.add(HeatingGui.chipTip(k, data(HeatSourceBlockEntity.D_CHIPS + k)));
        } else if (HeatingGui.inside(x, y, 146, 22, 20, 21)) {
            lines.add(Component.translatable("gui.frostescalation.heating.tip.load", data(HeatSourceBlockEntity.D_LOAD))
                    .withStyle(data(HeatSourceBlockEntity.D_LOAD) > 100 ? ChatFormatting.RED : ChatFormatting.WHITE));
            lines.add(Component.translatable("gui.frostescalation.heating.tip.radiators", data(HeatSourceBlockEntity.D_LINKS),
                    data(HeatSourceBlockEntity.D_EXTRA + 3)).withStyle(ChatFormatting.GRAY));
            if ((flags & HeatSourceBlockEntity.FLAG_TOO_LONG) != 0) {
                lines.add(Component.translatable("gui.frostescalation.heating.tip.too_long").withStyle(ChatFormatting.GOLD));
            }
            if ((flags & HeatSourceBlockEntity.FLAG_TOO_MANY) != 0) {
                lines.add(Component.translatable("gui.frostescalation.heating.tip.too_many").withStyle(ChatFormatting.GOLD));
            }
        } else if (tier() < 3 && HeatingGui.inside(x, y, BTN_X, BTN_Y, BTN_W, BTN_H)) {
            HeatingGui.costs(lines, tier(), costs());
        }
        if (!lines.isEmpty()) g.renderComponentTooltip(font, lines, mouseX, mouseY);
    }

    private List<UpgradeCost> costs() {
        try {
            return UpgradeCost.of(tier() == 1 ? HeatingConfig.REACTOR_UPGRADE_T2.get() : HeatingConfig.REACTOR_UPGRADE_T3.get());
        } catch (IllegalStateException e) {
            return List.of();
        }
    }
}
