package dev.frostbound.escalation.client.station;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;

import dev.frostbound.escalation.client.ClientState;
import dev.frostbound.escalation.heating.MachineHeartBlock;
import dev.frostbound.escalation.station.WeatherStationBlockEntity;
import dev.frostbound.escalation.weather.Wind;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.Rotation;

/**
 * The weather station: its model, plus the anemometer spinning with the wind (faster in gusts and blizzards) and the
 * vane turned to where the wind blows - the same deterministic wind the blizzard snow follows (weather.Wind).
 * Positions from tools/station_model.py weather().
 */
public class WeatherStationRenderer extends StationRenderer<WeatherStationBlockEntity> {
    private static final ModelResourceLocation CUPS = model("weather_cups", ""), VANE = model("weather_vane", "");

    public WeatherStationRenderer() {
        // WEATHER_OFFSET (16, 16, 0), WEATHER_SCALE 3; the console's centre at (24, 8) px of the structure
        super("weather_station", 16, 16, 0, 3, 24, 8);
    }

    public static java.util.List<ModelResourceLocation> parts() {
        return java.util.List.of(CUPS, VANE);
    }

    @Override
    protected void extra(WeatherStationBlockEntity be, float partialTick, PoseStack pose, MultiBufferSource buffers, int light, Rotation rotation) {
        if (be.getLevel() == null) return;
        double time = be.getLevel().getGameTime() + partialTick;
        double gust = Wind.gust(ClientState.day, time);
        boolean blizzard = be.getLevel().isRaining();
        var cutout = buffers.getBuffer(RenderType.cutout());
        // the cups turn about one revolution a second in a gust, faster in a storm
        double turns = time * (0.15 + 0.45 * gust) * (blizzard ? 1.8 : 1.0);
        pose.pushPose();
        pose.translate(24, 77.5, 24);
        pose.mulPose(Axis.YP.rotationDegrees((float) (turns * 360.0 % 360.0)));
        pose.scale(16, 16, 16);
        pose.translate(-0.5, 0, -0.5);
        draw(pose, cutout, CUPS, light, Rotation.NONE, false);
        pose.popPose();
        // the vane points where the wind blows to: Wind.angle is world radians (0 = +x, pi/2 = +z); undo the machine's turn
        Direction facing = be.getBlockState().getValue(MachineHeartBlock.FACING);
        double world = Math.toDegrees(Wind.angle(ClientState.day, time));
        float local = (float) (-(world) - (180 - facing.toYRot()));
        pose.pushPose();
        pose.translate(31.4, 70, 24);
        pose.mulPose(Axis.YP.rotationDegrees(local));
        pose.scale(16, 16, 16);
        pose.translate(-0.5, 0, -0.5);
        draw(pose, cutout, VANE, light, Rotation.NONE, false);
        pose.popPose();
    }
}
