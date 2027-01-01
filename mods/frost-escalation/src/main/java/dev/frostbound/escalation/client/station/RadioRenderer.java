package dev.frostbound.escalation.client.station;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;

import dev.frostbound.escalation.station.RadioBlockEntity;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.world.level.block.Rotation;

/**
 * The radio station and the foot of its mast (the sections and the antenna are their own blocks), plus the guy wires
 * from the three anchors up to the top of the third and the sixth section. Positions from tools/station_model.py radio().
 */
public class RadioRenderer extends StationRenderer<RadioBlockEntity> {
    private static final float[][] EYES = {{9.5f, 9.6f, 24f}, {102.5f, 9.6f, 24f}, {56f, 9.6f, 70.5f}};
    private static final float[] HEIGHTS = {64f, 112f};

    public RadioRenderer() {
        // RADIO_OFFSET (16, 16, 0), RADIO_SCALE 3; the station's centre at (56, 8) px of the structure
        super("radio_station", 16, 16, 0, 3, 56, 8);
    }

    @Override
    protected void extra(RadioBlockEntity be, float partialTick, PoseStack pose, MultiBufferSource buffers, int light, Rotation rotation) {
        VertexConsumer lines = buffers.getBuffer(RenderType.lines());
        var p = pose.last();
        for (float[] eye : EYES) {
            for (float h : HEIGHTS) {
                float dx = 56f - eye[0], dy = h - eye[1], dz = 24f - eye[2];
                float len = (float) Math.sqrt(dx * dx + dy * dy + dz * dz);
                lines.addVertex(p, eye[0], eye[1], eye[2]).setColor(0.16f, 0.17f, 0.19f, 1f).setNormal(p, dx / len, dy / len, dz / len);
                lines.addVertex(p, 56f, h, 24f).setColor(0.16f, 0.17f, 0.19f, 1f).setNormal(p, dx / len, dy / len, dz / len);
            }
        }
    }
}
