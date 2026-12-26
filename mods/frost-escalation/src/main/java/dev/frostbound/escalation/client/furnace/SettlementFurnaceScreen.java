package dev.frostbound.escalation.client.furnace;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.furnace.FurnaceConfig;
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
 * The furnace window, after the board "Окно печи": a brass frame with a dark panel. Left: the fuel and the heat of the
 * firebox. Middle: the air of the room big, the outside below, the air volume and the leaks. Right: a thermometer with
 * the cold zone and the target. Under them the upgrade button. Every number has a tooltip.
 */
public class SettlementFurnaceScreen extends AbstractContainerScreen<SettlementFurnaceMenu> {
    private static final ResourceLocation TEXTURE = FrostEscalation.id("textures/gui/settlement_furnace.png");
    private static final int TEXT = 0xF2E6CF, DIM = 0xA89A88, ORANGE = 0xF59A3A, RED = 0xF07A62, BLUE = 0x8FD0F2, BRASS_DARK = 0x3B2614;
    // positions inside the window
    private static final int HEAT_X = 28, HEAT_Y = 37, HEAT_H = 54;
    private static final int TEMP_X = 40, TEMP_Y = 19;
    private static final int BAR_X = 40, BAR_Y = 73, BAR_W = 102;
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
        // air volume of the room against the limit of the tier
        int cap = Math.max(1, data(3));
        int fill = Math.min(BAR_W, Math.round(BAR_W * data(2) / (float) cap));
        if (fill > 0) g.fill(x + BAR_X, y + BAR_Y, x + BAR_X + fill, y + BAR_Y + 3, flag(4) ? 0xFFE0533D : 0xFF8FD0F2);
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

        // the air of the room, big
        String big = hasRoom() ? signed(data(0) / 10.0) : "—";
        g.pose().pushPose();
        g.pose().translate(TEMP_X, TEMP_Y, 0);
        g.pose().scale(2f, 2f, 1f);
        g.drawString(font, big, 0, 0, hasRoom() && data(0) >= 100 ? TEXT : BLUE, false);
        g.pose().popPose();

        // state line: the fire and the room
        Component state;
        int stateColour;
        if (flag(2)) {
            state = Component.translatable("gui.frostescalation.furnace.no_draft");
            stateColour = RED;
        } else if (!hasRoom()) {
            state = Component.translatable("gui.frostescalation.furnace.no_room");
            stateColour = RED;
        } else if (data(14) > 0) {
            state = Component.literal("▲ ").append(Component.translatable("gui.frostescalation.furnace.warming"));
            stateColour = ORANGE;
        } else if (data(14) < 0) {
            state = Component.literal("▼ ").append(Component.translatable("gui.frostescalation.furnace.cooling"));
            stateColour = RED;
        } else if (flag(8) && data(6) >= 99 && data(0) / 10.0 < target() - 0.5) {
            // full fire and still below the target: the walls lose more than the tier gives
            state = Component.translatable("gui.frostescalation.furnace.too_weak");
            stateColour = ORANGE;
        } else {
            state = Component.translatable(flag(8) ? "gui.frostescalation.furnace.holding" : "gui.frostescalation.furnace.out");
            stateColour = flag(8) ? TEXT : DIM;
        }
        g.drawString(font, state, TEMP_X, 38, stateColour, false);
        Component outside = hasRoom()
                ? Component.translatable("gui.frostescalation.furnace.outside", signed(data(1) / 10.0))
                : Component.translatable("gui.frostescalation.furnace.heat_lost");
        g.drawString(font, outside, TEMP_X, 48, DIM, false);

        // air volume and leaks
        g.drawString(font, Component.translatable("gui.frostescalation.furnace.air", data(2), data(3)), 52, 62, flag(4) ? RED : TEXT, false);
        int leaks = data(4);
        Component leakLine = leaks > 0
                ? Component.translatable("gui.frostescalation.furnace.leaks", leaks)
                : Component.translatable("gui.frostescalation.furnace.no_leaks");
        g.drawString(font, leakLine, 52, 79, leaks > 0 ? ORANGE : DIM, false);

        // upgrade button label
        Component label = tier() >= 3 ? Component.translatable("gui.frostescalation.furnace.max_tier")
                : Component.translatable("gui.frostescalation.furnace.upgrade", tier() + 1);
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

    private static double target() {
        try {
            return FurnaceConfig.TARGET.get();
        } catch (IllegalStateException e) {
            return 20.0;
        }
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
        if (inside(x, y, TEMP_X, TEMP_Y, 100, 38)) {
            if (hasRoom()) {
                lines.add(Component.translatable("gui.frostescalation.furnace.tip.room", fmt(data(0) / 10.0)).withStyle(ChatFormatting.WHITE));
            } else {
                lines.add(Component.translatable("gui.frostescalation.furnace.tip.no_room").withStyle(ChatFormatting.WHITE));
            }
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.outside", fmt(data(1) / 10.0)).withStyle(ChatFormatting.GRAY));
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.power", data(6)).withStyle(ChatFormatting.GRAY));
            if (flag(2)) lines.add(Component.translatable("gui.frostescalation.furnace.tip.no_draft").withStyle(ChatFormatting.RED));
        } else if (inside(x, y, 8, 20, 26, 72)) {
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.heat", data(5)).withStyle(ChatFormatting.WHITE));
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.fuel", data(9)).withStyle(ChatFormatting.GRAY));
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.fuel_hint").withStyle(ChatFormatting.DARK_GRAY));
        } else if (inside(x, y, 40, 61, 104, 16)) {
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.air", data(2), data(3), data(15)).withStyle(ChatFormatting.WHITE));
            if (flag(4)) lines.add(Component.translatable("gui.frostescalation.furnace.tip.capped").withStyle(ChatFormatting.RED));
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.air_hint").withStyle(ChatFormatting.DARK_GRAY));
        } else if (inside(x, y, 40, 77, 104, 12)) {
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.leaks").withStyle(ChatFormatting.WHITE));
            addLeak(lines, data(10), "open", ChatFormatting.RED);
            addLeak(lines, data(11), "gaps", ChatFormatting.GOLD);
            addLeak(lines, data(12), "thin", ChatFormatting.YELLOW);
            addLeak(lines, data(13), "glass", ChatFormatting.AQUA);
            if (data(4) == 0) lines.add(Component.translatable("gui.frostescalation.furnace.tip.sealed").withStyle(ChatFormatting.GRAY));
        } else if (inside(x, y, 146, 18, 20, 90)) {
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.thermometer").withStyle(ChatFormatting.WHITE));
            lines.add(Component.translatable("gui.frostescalation.furnace.tip.thermometer_hint").withStyle(ChatFormatting.GRAY));
        } else if (inside(x, y, BTN_X, BTN_Y, BTN_W, BTN_H)) {
            if (tier() >= 3) {
                lines.add(Component.translatable("gui.frostescalation.furnace.tip.max_tier").withStyle(ChatFormatting.GRAY));
            } else {
                lines.add(Component.translatable("gui.frostescalation.furnace.tip.upgrade", tier() + 1).withStyle(ChatFormatting.WHITE));
                for (UpgradeCost cost : UpgradeCost.forTier(tier())) {
                    boolean enough = minecraft.player.isCreative() || cost.available(minecraft.player) >= cost.count();
                    MutableComponent line = Component.literal(cost.count() + " × ").append(cost.name());
                    lines.add(line.withStyle(enough ? ChatFormatting.GREEN : ChatFormatting.RED));
                }
            }
        }
        if (!lines.isEmpty()) g.renderComponentTooltip(font, lines, mouseX, mouseY);
    }

    private static void addLeak(List<Component> lines, int count, String key, ChatFormatting colour) {
        if (count > 0) lines.add(Component.translatable("gui.frostescalation.furnace.tip.leak_" + key, count).withStyle(colour));
    }

    private static String fmt(double c) {
        return String.format(Locale.ROOT, "%+.1f", c);
    }
}
