package dev.frostbound.escalation.client.station;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;

import dev.frostbound.escalation.station.SnowMelterBlockEntity;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.world.level.block.Rotation;

/**
 * The snow melter: its model, plus the water level in the sight glass and the snow lying on the grate of the bowl
 * (positions from tools/station_model.py melter()).
 */
public class SnowMelterRenderer extends StationRenderer<SnowMelterBlockEntity> {
    public SnowMelterRenderer() {
        // MELTER_OFFSET (16, 16, 16), MELTER_SCALE 2; the heart's centre at (24, 8) px of the structure
        super("snow_melter", 16, 16, 16, 2, 24, 8);
    }

    @Override
    protected void extra(SnowMelterBlockEntity be, float partialTick, PoseStack pose, MultiBufferSource buffers, int light, Rotation rotation) {
        VertexConsumer vc = buffers.getBuffer(RenderType.cutout());
        float water = Math.max(0, Math.min(1, be.clientWater()));
        if (water > 0.01f) {
            // water in the glass: the tube's glass runs from y 21 to 36 on the front face at z 0.9
            north(pose, vc, 28.6f, 21f, 30.4f, 21f + 15f * water, 0.84f, sprite("minecraft:block/water_still"), 0.25f, 0.46f, 0.89f, light);
        }
        float snow = Math.max(0, Math.min(1, be.clientSnow()));
        if (snow > 0.01f) {
            // snow on the grate of the bowl: from the grate (y 43.6) up to the rim (y 48)
            top(pose, vc, 2.5f, 2.5f, 45.5f, 45.5f, 43.7f + 4.2f * snow, sprite("minecraft:block/snow"), 1f, light);
        }
    }
}
