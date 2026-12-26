package dev.frostbound.escalation.client.furnace;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.furnace.SettlementFurnaceBlockEntity;
import dev.frostbound.escalation.furnace.SettlementFurnaceMenu;
import dev.frostbound.escalation.furnace.UpgradeCost;
import net.minecraft.ChatFormatting;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Inventory;

/**
 * The furnace window: a brass frame with a dark panel, almost no words. Left: the fuel and the heat of the firebox.
 * Middle: the air of the room big with a trend arrow, a red word only when something is wrong, then two bars: the air
 * against the tier's limit and the heat lost against the tier's power (the gaps part first). Right: a thermometer.
 * Under them the upgrade button. The numbers are in short tooltips.
 */
public class SettlementFurnaceScreen extends AbstractContainerScreen<SettlementFurnaceMenu> {
    private static final ResourceLocation TEXTURE = FrostEscalation.id("textures/gui/settlement_furnace.png");
    private static final int TEXT = 0xF2E6CF, ORANGE = 0xF59A3A, RED = 0xF07A62, BLUE = 0x8FD0F2, BRASS_DARK = 0x3B2614;
    // positions inside the window
    private static final int HEAT_X = 28, HEAT_Y = 37, HEAT_H = 54;
    private static final int TEMP_X = 40, TEMP_Y = 25;
    private static final int BAR_X = 52, BAR_W = 92, AIR_Y = 64, LOSS_Y = 79;
    private static final int BTN_X = 40, BTN_Y = 92, BTN_W = 102, BTN_H = 13;
    private static final int THERMO_X = 151, THERMO_TOP = 21, THERMO_BOTTOM = 105;
    private static final double THERMO_MIN = -30, THERMO_MAX = 40;

    public SettlementFurnaceScreen(SettlementFurnaceMenu menu, Inventory inventory, Component title) {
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

    private boolean flag(int f) {
        return (data(8) & f) != 0;
    }

    private boolean hasRoom() {
        return data(0) != SettlementFurnaceBlockEntity.NO_ROOM;
    }

    private int tier() {
        return Mth.clamp(data(7), 1, 3);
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
        // heat of the firebox, filling from the bottom
        int heat = Math.round(HEAT_H * data(5) / 100f);
        if (heat > 0) {
            g.fill(x + HEAT_X, y + HEAT_Y + HEAT_H - heat, x + HEAT_X + 4, y + HEAT_Y + HEAT_H, 0xFFF59A3A);
            g.fill(x + HEAT_X, y + HEAT_Y + HEAT_H - heat, x + HEAT_X + 4, y + HEAT_Y + HEAT_H - heat + 1, 0xFFFFE08A);
        }
        if (hasRoom()) {
            // air of the room against the limit of the tier, red when the room is bigger
            int fill = Math.min(BAR_W, Math.round(BAR_W * data(2) / (float) Math.max(1, data(3))));
            if (fill > 0) g.fill(x + BAR_X, y + AIR_Y, x + BAR_X + fill, y + AIR_Y + 4, flag(4) ? 0xFFE0533D : 0xFF8FD0F2);
            // heat lost at the target against the power of the tier: through gaps (red) and walls (brass)
            int all = Math.min(BAR_W, Math.round(BAR_W * data(16) / 100f));
            int gaps = Math.min(all, Math.round(BAR_W * data(17) / 100f));
            if (all > 0) g.fill(x + BAR_X, y + LOSS_Y, x + BAR_X + all, y + LOSS_Y + 4, 0xFFC9963F);
            if (gaps > 0) g.fill(x + BAR_X, y + LOSS_Y, x + BAR_X + gaps, y + LOSS_Y + 4, 0xFFE0533D);
            // more than the furnace can give: the end of the bar blinks
            if (data(16) > 100 && (System.currentTimeMillis() / 400) % 2 == 0) {
                g.fill(x + BAR_X + BAR_W - 3, y + LOSS_Y - 1, x + BAR_X + BAR_W, y + LOSS_Y + 5, 0xFFFF3B2A);
            }
        }
        // thermometer: the room, or the outside when there is no room
        double c = (hasRoom() ? data(0) : data(1)) / 10.0;
        int top = thermoY(c);
        boolean cold = c < 10;
        g.fill(x + THERMO_X, y + top, x + THERMO_X + 8, y + THERMO_BOTTOM, cold ? 0xFF7FC4F0 : 0xFFE8743A);
        g.fill(x + THERMO_X + 1, y + top, x + THERMO_X + 2, y + THERMO_BOTTOM, cold ? 0xFFB9E2F8 : 0xFFF6A066);
        // upgrade button: normal, hovered, or greyed out at the last tier
        boolean last = tier() >= 3;
        boolean hover = !last && inside(mouseX - x, mouseY - y, BTN_X, BTN_Y, BTN_W, BTN_H);
        g.blit(TEXTURE, x + BTN_X, y + BTN_Y, 0, last ? 234 : hover ? 221 : 208, BTN_W, BTN_H);
    }

    private static int thermoY(double c) {
        double k = (Mth.clamp(c, THERMO_MIN, THERMO_MAX) - THERMO_MIN) / (THERMO_MAX - THERMO_MIN);
        return (int) Math.round(THERMO_BOTTOM - k * (THERMO_BOTTOM - THERMO_TOP));
    }

    @Override
    protected void renderLabels(GuiGraphics g, int mouseX, int mouseY) {
        g.drawString(font, title, titleLabelX, titleLabelY, BRASS_DARK, false);
        // tier plate in the top right corner
        g.fill(146, 4, 168, 14, 0xFF3B2614);
        g.drawCenteredString(font, "T" + tier(), 157, 5, 0xF0CF7E);
        g.drawString(font, playerInventoryTitle, inventoryLabelX, inventoryLabelY, BRASS_DARK, false);

        // the air of the room, big, and which way it goes
        String big = hasRoom() ? signed(data(0) / 10.0) : "—";
        g.pose().pushPose();
        g.pose().translate(TEMP_X, TEMP_Y, 0);
        g.pose().scale(2f, 2f, 1f);
        g.drawString(font, big, 0, 0, hasRoom() && data(0) >= 100 ? TEXT : BLUE, false);
        g.pose().popPose();
        if (hasRoom() && data(14) != 0) {
            g.drawString(font, data(14) > 0 ? "▲" : "▼", TEMP_X + font.width(big) * 2 + 4, TEMP_Y + 4,
                    data(14) > 0 ? ORANGE : BLUE, false);
        }

        // a word only when something is wrong
        Component warning = flag(2) ? Component.translatable("gui.frostescalation.furnace.no_draft")
                : !hasRoom() ? Component.translatable("gui.frostescalation.furnace.no_room") : null;
        if (warning != null) g.drawString(font, warning, TEMP_X, 45, RED, false);

        // upgrade button label
        Component label = Component.translatable(tier() >= 3 ? "gui.frostescalation.furnace.max_tier" : "gui.frostescalation.furnace.upgrade");
        g.drawString(font, label, BTN_X + (BTN_W - font.width(label)) / 2, BTN_Y + 3, tier() >= 3 ? 0x6E5A3E : BRASS_DARK, false);
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) {
        if (button == 0 && tier() < 3 && inside((int) mouseX - leftPos, (int) mouseY - topPos, BTN_X, BTN_Y, BTN_W, BTN_H)) {
            minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1.0f));
            minecraft.gameMode.handleInventoryButtonClick(menu.containerId, SettlementFurnaceMenu.BUTTON_UPGRADE);
            return true;
        }
        return super.mouseClicked(mouseX, mouseY, button);
    }

    private static boolean inside(int x, int y, int rx, int ry, int w, int h) {
        return x >= rx && x < rx + w && y >= ry && y < ry + h;
    }

    private static String signed(double c) {
        long r = Math.round(c);
        return (r > 0 ? "+" : r < 0 ? "−" : "") + Math.abs(r) + "°";
    }

    private void tooltips(GuiGraphics g, int x, int y, int mouseX, int mouseY) {
        List<Component> lines = new ArrayList<>();
        if (inside(x, y, TEMP_X, TEMP_Y - 2, 100, 32)) {
            lines.add((hasRoom() ? Component.translatable("gui.frostescalation.furnace.tip.room", fmt(data(0) / 10.0))
                    : Component.translatable("gui.frostescalation.furnace.tip.no_room")).withStyle(ChatFormatting.WHITE));
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.outside", fmt(data(1) / 10.0)).withStyle(ChatFormatting.GRAY));
            if (flag(2)) lines.add(Component.translatable("gui.frostescalation.furnace.tip.no_draft").withStyle(ChatFormatting.RED));
        } else if (inside(x, y, 8, 20, 26, 72)) {
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.fire", data(5), data(9)).withStyle(ChatFormatting.WHITE));
        } else if (hasRoom() && inside(x, y, TEMP_X, AIR_Y - 4, 104, 12)) {
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.air", data(2), data(3)).withStyle(ChatFormatting.WHITE));
            if (flag(4)) lines.add(Component.translatable("gui.frostescalation.furnace.tip.capped").withStyle(ChatFormatting.RED));
        } else if (hasRoom() && inside(x, y, TEMP_X, LOSS_Y - 4, 104, 12)) {
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.loss", data(16))
                    .withStyle(data(16) > 100 ? ChatFormatting.RED : ChatFormatting.WHITE));
            int gaps = data(10) + data(11);
            if (gaps > 0) lines.add(Component.translatable("gui.frostescalation.furnace.tip.gaps", gaps).withStyle(ChatFormatting.GOLD));
        } else if (inside(x, y, 146, 18, 20, 90)) {
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.thermometer").withStyle(ChatFormatting.GRAY));
        } else if (tier() < 3 && inside(x, y, BTN_X, BTN_Y, BTN_W, BTN_H)) {
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.upgrade", tier() + 1).withStyle(ChatFormatting.WHITE));
            for (UpgradeCost cost : UpgradeCost.forTier(tier())) {
                boolean enough = minecraft.player.isCreative() || cost.available(minecraft.player) >= cost.count();
                MutableComponent line = Component.literal(cost.count() + " × ").append(cost.name());
                lines.add(line.withStyle(enough ? ChatFormatting.GREEN : ChatFormatting.RED));
            }
        }
        if (!lines.isEmpty()) g.renderComponentTooltip(font, lines, mouseX, mouseY);
    }

    private static String fmt(double c) {
        return String.format(Locale.ROOT, "%+.1f", c);
    }
}
