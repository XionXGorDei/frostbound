package dev.frostbound.escalation.client.heating;

import java.util.List;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.heating.HeatSourceBlockEntity;
import dev.frostbound.escalation.heating.MachineHeartBlock;
import dev.frostbound.escalation.heating.Multiblock;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.client.model.data.ModelData;

/**
 * Draws a formed boiler or reactor from the models of tools/heating_model.py. They are stored at 1/scale around an
 * offset (in pixels of the structure, its north-west corner at the floor), so the pose: centre of the heart, turn to
 * the facing, back to the corner (the heart is the middle of the front row: 40 px in, 8 px deep), offset, scale.
 */
public class MachineRenderer<T extends HeatSourceBlockEntity> implements BlockEntityRenderer<T> {
    private static final float[] SHADE = {0.5f, 1.0f, 0.8f, 0.8f, 0.6f, 0.6f};
    private final ModelResourceLocation[] tiers, glow;
    private final float ox, oy, oz, scale;

    public MachineRenderer(String name, float ox, float oy, float oz, float scale) {
        this.tiers = new ModelResourceLocation[] {model(name, "t1"), model(name, "t2"), model(name, "t3")};
        this.glow = new ModelResourceLocation[] {model(name, "t1_glow"), model(name, "t2_glow"), model(name, "t3_glow")};
        this.ox = ox / 16f;
        this.oy = oy / 16f;
        this.oz = oz / 16f;
        this.scale = scale;
    }

    static ModelResourceLocation model(String name, String suffix) {
        return ModelResourceLocation.standalone(FrostEscalation.id("block/heating/" + name + "_" + suffix));
    }

    static List<ModelResourceLocation> models(String name) {
        return List.of(model(name, "t1"), model(name, "t2"), model(name, "t3"), model(name, "t1_glow"), model(name, "t2_glow"),
                model(name, "t3_glow"));
    }

    @Override
    public void render(T be, float partialTick, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        BlockState state = be.getBlockState();
        if (!state.getValue(MachineHeartBlock.FORMED)) return;
        Direction facing = state.getValue(MachineHeartBlock.FACING);
        int tier = Mth.clamp(be.tier(), 1, 3);
        boolean lit = state.getValue(MachineHeartBlock.LIT);
        Rotation rotation = Multiblock.rotation(facing);
        int packed = light(be.getLevel(), be.getBlockPos(), facing);
        pose.pushPose();
        pose.translate(0.5, 0, 0.5);
        pose.mulPose(Axis.YP.rotationDegrees(180 - facing.toYRot()));
        pose.translate(-2.5, 0, -0.5);
        pose.translate(ox, oy, oz);
        pose.scale(scale, scale, scale);
        VertexConsumer cutout = buffers.getBuffer(RenderType.cutout());
        draw(pose, cutout, tiers[tier - 1], packed, rotation, true);
        if (lit) draw(pose, cutout, glow[tier - 1], LightTexture.FULL_BRIGHT, rotation, false);
        pose.popPose();
    }

    private static void draw(PoseStack pose, VertexConsumer consumer, ModelResourceLocation location, int light, Rotation rotation,
                             boolean shade) {
        BakedModel model = Minecraft.getInstance().getModelManager().getModel(location);
        RandomSource random = RandomSource.create(42);
        int[] lights = {light, light, light, light};
        for (Direction side : Direction.values()) put(pose, consumer, model.getQuads(null, side, random, ModelData.EMPTY, null), lights, rotation, shade);
        put(pose, consumer, model.getQuads(null, null, random, ModelData.EMPTY, null), lights, rotation, shade);
    }

    private static void put(PoseStack pose, VertexConsumer consumer, List<BakedQuad> quads, int[] lights, Rotation rotation, boolean shade) {
        for (BakedQuad quad : quads) {
            float s = shade && quad.isShade() ? SHADE[rotation.rotate(quad.getDirection()).ordinal()] : 1f;
            consumer.putBulkData(pose.last(), quad, new float[] {s, s, s, s}, 1f, 1f, 1f, 1f, lights, OverlayTexture.NO_OVERLAY, false);
        }
    }

    /** Light of the air in front of the machine and at the heart, whichever is brighter. */
    private static int light(Level level, BlockPos heart, Direction facing) {
        if (level == null) return LightTexture.FULL_BRIGHT;
        int a = LevelRenderer.getLightColor(level, heart.above());
        int b = LevelRenderer.getLightColor(level, heart.relative(facing));
        return LightTexture.pack(Math.max(LightTexture.block(a), LightTexture.block(b)), Math.max(LightTexture.sky(a), LightTexture.sky(b)));
    }

    @Override
    public AABB getRenderBoundingBox(T be) {
        return be.renderBox();
    }

    @Override
    public int getViewDistance() {
        return 128;
    }
}
