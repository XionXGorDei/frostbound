package dev.frostbound.escalation.client.station;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;

import dev.frostbound.escalation.station.ControlPanelBlockEntity;
import net.minecraft.Util;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.world.level.block.Rotation;

/**
 * The base control panel: its model, plus the live screens - each of the three shows its group of machines as up to
 * eight bars (green fine, amber watch, red trouble) - and the beacon on the middle screen blinking red while anything
 * needs attention. Positions from tools/station_model.py panel().
 */
public class ControlPanelRenderer extends StationRenderer<ControlPanelBlockEntity> {
    private static final float[][] COLOURS = {{0.5f, 0.83f, 0.42f}, {0.94f, 0.75f, 0.29f}, {0.94f, 0.48f, 0.38f}};

    public ControlPanelRenderer() {
        // PANEL_OFFSET (16, 16, 16), PANEL_SCALE 2; the console's centre at (24, 8) px of the structure
        super("control_panel", 16, 16, 16, 2, 24, 8);
    }

    @Override
    protected void extra(ControlPanelBlockEntity be, float partialTick, PoseStack pose, MultiBufferSource buffers, int light, Rotation rotation) {
        if (!be.clientPowered()) return;
        VertexConsumer vc = buffers.getBuffer(RenderType.cutout());
        TextureAtlasSprite white = sprite("minecraft:block/white_concrete");
        int[] values = be.screenValues(), alerts = be.screenAlerts();
        for (int screen = 0; screen < 3; screen++) {
            float x0 = screen * 16 + 3.2f;
            for (int k = 0; k < 8; k++) {
                int a = alerts[screen * 8 + k];
                if (a < 0) continue;
                float y = 25.4f - k * 1.3f;
                float w = 9.6f * Math.max(0.05f, Math.min(1, values[screen * 8 + k] / 100f));
                float[] c = COLOURS[Math.max(0, Math.min(2, a))];
                north(pose, vc, x0, y - 0.9f, x0 + w, y, 9.8f, white, c[0], c[1], c[2], LightTexture.FULL_BRIGHT);
            }
        }
        if (be.clientAlarm() && (Util.getMillis() / 500) % 2 == 0) {
            north(pose, vc, 22.2f, 28.2f, 25.8f, 30.3f, 11.4f, white, 1f, 0.25f, 0.2f, LightTexture.FULL_BRIGHT);
        }
    }
}
