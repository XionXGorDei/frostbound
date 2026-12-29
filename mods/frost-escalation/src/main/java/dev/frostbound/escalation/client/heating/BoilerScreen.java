package dev.frostbound.escalation.client.heating;

import java.util.ArrayList;
import java.util.List;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.furnace.UpgradeCost;
import dev.frostbound.escalation.heating.BoilerMenu;
import dev.frostbound.escalation.heating.HeatSourceBlockEntity;
import dev.frostbound.escalation.heating.HeatingConfig;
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
 * The boiler window, in the spirit of the settlement furnace's: fuel and the heat of the firebox on the left with the
 * liquid fuel gauge, the air of the boiler room big, a chip per radiator on the main (a house coloured by its air and a
 * bar), a pressure gauge (how much of the power the main takes), a thermometer, the upgrade button. Numbers in tooltips.
 */
public class BoilerScreen extends AbstractContainerScreen<BoilerMenu> {
    private static final ResourceLocation TEXTURE = FrostEscalation.id("textures/gui/boiler.png");
    private static final int BTN_X = 46, BTN_Y = 92, BTN_W = 96, BTN_H = 13;

    public BoilerScreen(BoilerMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
        imageWidth = 176;
        imageHeight = 206;
        inventoryLabelY = 113;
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
        renderTooltip(g, mouseX, mouseY);
        tooltips(g, mouseX - leftPos, mouseY - topPos, mouseX, mouseY);
    }

    @Override
    protected void renderBg(GuiGraphics g, float partialTick, int mouseX, int mouseY) {
        int x = leftPos, y = topPos;
        g.blit(TEXTURE, x, y, 0, 0, imageWidth, imageHeight);
        HeatingGui.vbar(g, x + 28, y + 37, 4, 54, data(HeatSourceBlockEntity.D_CORE) / 100.0, 0xFFF59A3A, 0xFFFFE08A);
        HeatingGui.vbar(g, x + 34, y + 37, 6, 54, data(HeatSourceBlockEntity.D_EXTRA + 1) / 100.0, 0xFFC9A23A, 0xFFF0D36A);
        int links = data(HeatSourceBlockEntity.D_LINKS);
        for (int k = 0; k < 8 && k < links; k++) {
            int cx = x + 46 + (k % 4) * 24, cy = y + 52 + (k / 4) * 18;
            int t = data(HeatSourceBlockEntity.D_CHIPS + k);
            HeatingGui.house(g, cx + 3, cy + 3, HeatingGui.roomColour(t));
            double frac = t == HeatSourceBlockEntity.NO_ROOM ? 0 : (t / 10.0 + 30) / 55.0;
            HeatingGui.vbar(g, cx + 15, cy + 3, 3, 9, frac, HeatingGui.roomColour(t), 0xFFFFFFFF);
        }
        HeatingGui.needle(g, x + 156, y + 32, 9, data(HeatSourceBlockEntity.D_LOAD) / 100.0);
        int air = data(HeatSourceBlockEntity.D_AIR);
        double c = (air != HeatSourceBlockEntity.NO_ROOM ? air : data(HeatSourceBlockEntity.D_OUT)) / 10.0;
        HeatingGui.thermometer(g, x + 151, y + 50, y + 105, c);
        boolean last = tier() >= 3;
        boolean hover = !last && HeatingGui.inside(mouseX - x, mouseY - y, BTN_X, BTN_Y, BTN_W, BTN_H);
        g.blit(TEXTURE, x + BTN_X, y + BTN_Y, 0, last ? 234 : hover ? 221 : 208, BTN_W, BTN_H);
    }

    @Override
    protected void renderLabels(GuiGraphics g, int mouseX, int mouseY) {
        g.drawString(font, title, titleLabelX, titleLabelY, HeatingGui.BRASS_DARK, false);
        g.fill(146, 4, 168, 14, 0xFF3B2614);
        g.drawCenteredString(font, "T" + tier(), 157, 5, 0xF0CF7E);
        g.drawString(font, playerInventoryTitle, inventoryLabelX, inventoryLabelY, HeatingGui.BRASS_DARK, false);
        HeatingGui.bigNumber(g, font, 46, 21, data(HeatSourceBlockEntity.D_AIR), data(HeatSourceBlockEntity.D_TREND));
        Component warning = HeatingGui.warning(data(HeatSourceBlockEntity.D_FLAGS));
        if (warning != null) g.drawString(font, warning, 46, 39, HeatingGui.RED, false);
        Component label = Component.translatable(tier() >= 3 ? "gui.frostescalation.heating.max_tier" : "gui.frostescalation.heating.upgrade");
        g.drawString(font, label, BTN_X + (BTN_W - font.width(label)) / 2, BTN_Y + 3, tier() >= 3 ? 0x6E5A3E : HeatingGui.BRASS_DARK, false);
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (button == 0 && tier() < 3 && HeatingGui.inside((int) mouseX - leftPos, (int) mouseY - topPos, BTN_X, BTN_Y, BTN_W, BTN_H)) {
            minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1.0f));
            minecraft.gameMode.handleInventoryButtonClick(menu.containerId, BoilerMenu.BUTTON_UPGRADE);
            return true;
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    private void tooltips(GuiGraphics g, int x, int y, int mouseX, int mouseY) {
        List<Component> lines = new ArrayList<>();
        int flags = data(HeatSourceBlockEntity.D_FLAGS);
        if (HeatingGui.inside(x, y, 46, 19, 96, 28)) {
            int air = data(HeatSourceBlockEntity.D_AIR);
            lines.add(air == HeatSourceBlockEntity.NO_ROOM
                    ? Component.translatable("gui.frostescalation.heating.tip.no_room").withStyle(ChatFormatting.WHITE)
                    : Component.translatable("gui.frostescalation.heating.tip.room", HeatingGui.fmt(air / 10.0)).withStyle(ChatFormatting.WHITE));
            lines.add(Component.translatable("gui.frostescalation.heating.tip.outside", HeatingGui.fmt(data(HeatSourceBlockEntity.D_OUT) / 10.0))
                    .withStyle(ChatFormatting.GRAY));
            if ((flags & HeatSourceBlockEntity.FLAG_NO_DRAFT) != 0) {
                lines.add(Component.translatable("gui.frostescalation.heating.tip.no_draft").withStyle(ChatFormatting.RED));
            }
        } else if (HeatingGui.inside(x, y, 8, 20, 25, 72)) {
            lines.add(Component.translatable("gui.frostescalation.heating.tip.fire", data(HeatSourceBlockEntity.D_CORE),
                    data(HeatSourceBlockEntity.D_EXTRA)).withStyle(ChatFormatting.WHITE));
        } else if (HeatingGui.inside(x, y, 33, 27, 8, 65)) {
            lines.add(Component.translatable("gui.frostescalation.heating.tip.tank", data(HeatSourceBlockEntity.D_EXTRA + 1)).withStyle(ChatFormatting.WHITE));
        } else if (HeatingGui.inside(x, y, 46, 52, 96, 32)) {
            int k = ((x - 46) / 24) + ((y - 52) / 18) * 4;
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
            return UpgradeCost.of(tier() == 1 ? HeatingConfig.BOILER_UPGRADE_T2.get() : HeatingConfig.BOILER_UPGRADE_T3.get());
        } catch (IllegalStateException e) {
            return List.of();
        }
    }
}
