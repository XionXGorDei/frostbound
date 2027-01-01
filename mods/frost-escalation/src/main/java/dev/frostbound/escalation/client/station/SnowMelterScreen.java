package dev.frostbound.escalation.client.station;

import java.util.ArrayList;
import java.util.List;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.client.heating.HeatingGui;
import dev.frostbound.escalation.station.SnowMelterBlockEntity;
import dev.frostbound.escalation.station.SnowMelterMenu;
import net.minecraft.ChatFormatting;
import net.minecraft.Util;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Inventory;

/**
 * The snow melter window: the melter itself is drawn in the middle (tools/station_gui.py melter()) and filled from its
 * state: snow in the bowl, water behind the glass (pale blue when it froze), fire in the door. The cloud lights up
 * while the open bowl catches snow, the house while the room's warmth melts it. One red word when something is wrong;
 * numbers in tooltips.
 */
public class SnowMelterScreen extends AbstractContainerScreen<SnowMelterMenu> {
    private static final ResourceLocation TEXTURE = FrostEscalation.id("textures/gui/snow_melter.png");
    private static final String[] CLOUD = {"..xxx....", ".xxxxx.x.", "xxxxxxxxx", ".xxxxxxx.", "..x.x.x..", ".x.x.x...", "..x.x.x.."};
    private static final String[] HOUSE = {"...xx...", "..xxxx..", ".xxxxxx.", "xxxxxxxx", ".x....x.", ".x.xx.x.", ".x.xx.x.", ".xxxxxx."};
    private static final String[] FLAME = {"......o.......", ".....oo.......", ".....oyo......", "....oyyo..o...", "...oyyyoo.o...",
            "...oyywyooo...", "..oyywwyyoo...", "..oyywwwyyo...", ".oyyywwwyyo...", ".oyywwwwwyo...", ".oyywwwwyyo...", "..oyywwyyo....",
            "...oyyyyo.....", "....oooo......"};

    public SnowMelterScreen(SnowMelterMenu menu, Inventory inventory, Component title) {
        super(menu, inventory, title);
        imageWidth = 176;
        imageHeight = 166;
        titleLabelX = 8;
        titleLabelY = 5;
        inventoryLabelY = 10000;
    }

    private int data(int i) {
        return menu.get(i);
    }

    private boolean flag(int f) {
        return (data(SnowMelterBlockEntity.D_FLAGS) & f) != 0;
    }

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        super.render(g, mouseX, mouseY, partialTick);
        tooltips(g, mouseX - leftPos, mouseY - topPos, mouseX, mouseY);
        renderTooltip(g, mouseX, mouseY);
    }

    @Override
    protected void renderBg(GuiGraphics g, float partialTick, int mouseX, int mouseY) {
        int x = leftPos, y = topPos;
        g.blit(TEXTURE, x, y, 0, 0, imageWidth, imageHeight);
        // snow in the bowl: rows from y 25 up to y 18, the bowl narrows to the bottom
        double snow = Mth.clamp(data(SnowMelterBlockEntity.D_SNOW) / 1000.0, 0, 1);
        int rows = (int) Math.round(snow * 8);
        for (int k = 0; k < rows; k++) {
            int yy = 25 - k;
            int left = 61 + (yy - 18) * 4 / 7, right = 114 - (yy - 18) * 4 / 7;
            g.fill(x + left, y + yy, x + right + 1, y + yy + 1, k == rows - 1 ? 0xFFF4FAFF : (k % 3 == 0 ? 0xFFC9DDEE : 0xFFE3EFF8));
        }
        // water behind the glass (x 80..95, y 33..52)
        int tank = Math.max(1, data(SnowMelterBlockEntity.D_TANK));
        double water = Mth.clamp(data(SnowMelterBlockEntity.D_WATER) / (double) tank, 0, 1);
        int h = (int) Math.round(water * 20);
        if (h > 0) {
            boolean frozen = flag(SnowMelterBlockEntity.FLAG_FROZEN);
            int body = frozen ? 0xFFA8D8F0 : 0xFF2F6FC8, surface = frozen ? 0xFFE6F6FD : 0xFF7FB4F0;
            g.fill(x + 80, y + 53 - h, x + 96, y + 53, body);
            g.fill(x + 80, y + 53 - h, x + 96, y + 54 - h, surface);
            if (!frozen && flag(SnowMelterBlockEntity.FLAG_WORKING)) {
                long t = Util.getMillis() / 120;
                for (int k = 0; k < 3; k++) {
                    int bx = 82 + (int) ((t * 3 + k * 5) % 12), by = 52 - (int) ((t + k * 4) % Math.max(1, h));
                    g.fill(x + bx, y + by, x + bx + 1, y + by + 1, 0xFFB9D8F8);
                }
            }
        }
        // fire in the door (x 83..92, y 64..71)
        if (flag(SnowMelterBlockEntity.FLAG_LIT)) {
            long t = Util.getMillis() / 90;
            for (int col = 0; col < 10; col++) {
                int top = 64 + (int) ((t + col * 7) % 4);
                g.fill(x + 83 + col, y + top, x + 84 + col, y + 72, col % 3 == 0 ? 0xFFF59A3A : 0xFFE2661A);
                g.fill(x + 83 + col, y + top + 3, x + 84 + col, y + 72, 0xFFFFE08A);
            }
            for (int yy : new int[] {66, 69}) g.fill(x + 83, y + yy, x + 93, y + yy + 1, 0xFF282B33);
        }
        // icons
        if (flag(SnowMelterBlockEntity.FLAG_COLLECT)) sprite(g, x + 15, y + 21, CLOUD, 0xFFDCEEFF);
        if (flag(SnowMelterBlockEntity.FLAG_ROOM)) sprite(g, x + 16, y + 39, HOUSE, 0xFFF59A3A);
        int burn = data(SnowMelterBlockEntity.D_BURN);
        if (burn > 0) {
            int cut = 14 - (int) Math.ceil(burn / 1000.0 * 14);
            for (int j = cut; j < FLAME.length; j++) {
                for (int i = 0; i < FLAME[j].length(); i++) {
                    char ch = FLAME[j].charAt(i);
                    int col = ch == 'o' ? 0xFFC9461C : ch == 'y' ? 0xFFF59A3A : ch == 'w' ? 0xFFFFE08A : 0;
                    if (col != 0) g.fill(x + 15 + i, y + 60 + j, x + 16 + i, y + 61 + j, col);
                }
            }
        }
        // thermometer of the vat, -30 .. +70 C, at x 157..164, y 18..74
        double c = data(SnowMelterBlockEntity.D_TEMP) / 10.0;
        int fill = (int) Math.round(Mth.clamp((c + 30) / 100.0, 0, 1) * 56);
        if (fill > 0) g.fill(x + 158, y + 75 - fill, x + 164, y + 75, c < 0 ? 0xFF7FC4F0 : c < 20 ? 0xFFE8C46A : 0xFFE2661A);
    }

    private static void sprite(GuiGraphics g, int x, int y, String[] rows, int colour) {
        for (int j = 0; j < rows.length; j++) {
            for (int i = 0; i < rows[j].length(); i++) if (rows[j].charAt(i) == 'x') g.fill(x + i, y + j, x + i + 1, y + j + 1, colour);
        }
    }

    @Override
    protected void renderLabels(GuiGraphics g, int mouseX, int mouseY) {
        g.drawString(font, title, titleLabelX, titleLabelY, 0x3B2614, false);
        Component warning = null;
        if (flag(SnowMelterBlockEntity.FLAG_FROZEN)) warning = Component.translatable("gui.frostescalation.melter.frozen");
        else if (flag(SnowMelterBlockEntity.FLAG_FULL)) warning = Component.translatable("gui.frostescalation.melter.full");
        else if (flag(SnowMelterBlockEntity.FLAG_NO_SNOW)) warning = Component.translatable("gui.frostescalation.melter.no_snow");
        if (warning != null) g.drawString(font, warning, 8, 71, HeatingGui.RED, false);
    }

    private void tooltips(GuiGraphics g, int x, int y, int mouseX, int mouseY) {
        List<Component> lines = new ArrayList<>();
        if (HeatingGui.inside(x, y, 58, 15, 60, 12)) {
            lines.add(Component.translatable("gui.frostescalation.melter.tip.snow", data(SnowMelterBlockEntity.D_SNOW) / 10)
                    .withStyle(ChatFormatting.WHITE));
            lines.add(Component.translatable("gui.frostescalation.melter.tip.snow_hint").withStyle(ChatFormatting.GRAY));
        } else if (HeatingGui.inside(x, y, 78, 31, 20, 24)) {
            lines.add(Component.translatable("gui.frostescalation.melter.tip.water", data(SnowMelterBlockEntity.D_WATER),
                    data(SnowMelterBlockEntity.D_TANK)).withStyle(ChatFormatting.WHITE));
            int rate = data(SnowMelterBlockEntity.D_RATE);
            if (rate > 0) lines.add(Component.translatable("gui.frostescalation.melter.tip.rate", rate / 10).withStyle(ChatFormatting.GRAY));
            if (flag(SnowMelterBlockEntity.FLAG_FROZEN)) {
                lines.add(Component.translatable("gui.frostescalation.melter.tip.frozen").withStyle(ChatFormatting.AQUA));
            }
        } else if (HeatingGui.inside(x, y, 13, 18, 16, 12)) {
            lines.add(Component.translatable(flag(SnowMelterBlockEntity.FLAG_COLLECT) ? "gui.frostescalation.melter.tip.sky_on"
                    : "gui.frostescalation.melter.tip.sky_off").withStyle(ChatFormatting.GRAY));
        } else if (HeatingGui.inside(x, y, 13, 37, 14, 12)) {
            lines.add(Component.translatable(flag(SnowMelterBlockEntity.FLAG_ROOM) ? "gui.frostescalation.melter.tip.room_on"
                    : "gui.frostescalation.melter.tip.room_off").withStyle(ChatFormatting.GRAY));
        } else if (HeatingGui.inside(x, y, 13, 58, 16, 16) || HeatingGui.inside(x, y, 80, 61, 16, 14)) {
            int burn = data(SnowMelterBlockEntity.D_BURN);
            lines.add(burn > 0 ? Component.translatable("gui.frostescalation.melter.tip.fire", burn / 10).withStyle(ChatFormatting.WHITE)
                    : Component.translatable("gui.frostescalation.melter.tip.no_fire").withStyle(ChatFormatting.GRAY));
        } else if (HeatingGui.inside(x, y, 152, 16, 16, 61)) {
            lines.add(Component.translatable("gui.frostescalation.melter.tip.vat", HeatingGui.fmt(data(SnowMelterBlockEntity.D_TEMP) / 10.0))
                    .withStyle(ChatFormatting.WHITE));
            lines.add(Component.translatable("gui.frostescalation.heating.tip.outside", HeatingGui.fmt(data(SnowMelterBlockEntity.D_OUT) / 10.0))
                    .withStyle(ChatFormatting.GRAY));
        }
        if (!lines.isEmpty()) g.renderComponentTooltip(font, lines, mouseX, mouseY);
    }
}
