package dev.frostbound.escalation.client.station;

import java.util.List;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.heating.FormedMachine;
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
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.inventory.InventoryMenu;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.client.model.data.ModelData;

/**
 * Draws a formed station machine from its model of tools/station_model.py, stored at 1/scale around an offset (in
 * pixels of the structure, its north-west floor corner at 0). The pose: centre of the heart, turn to the facing, back
 * to the corner (the heart's centre sits at hx, hz pixels of the structure), then offset and scale. Subclasses draw
 * moving or changing parts in {@link #extra}, in pixels of the structure.
 */
public class StationRenderer<T extends BlockEntity & FormedMachine> implements BlockEntityRenderer<T> {
    private static final float[] SHADE = {0.5f, 1.0f, 0.8f, 0.8f, 0.6f, 0.6f};
    private final ModelResourceLocation main, glow;
    private final float ox, oy, oz, scale, hx, hz;

    public StationRenderer(String name, float ox, float oy, float oz, float scale, float hx, float hz) {
        this.main = model(name, "");
        this.glow = model(name, "_glow");
        this.ox = ox / 16f;
        this.oy = oy / 16f;
        this.oz = oz / 16f;
        this.scale = scale;
        this.hx = hx / 16f;
        this.hz = hz / 16f;
    }

    static ModelResourceLocation model(String name, String suffix) {
        return ModelResourceLocation.standalone(FrostEscalation.id("block/station/" + name + suffix));
    }

    public static List<ModelResourceLocation> models(String name) {
        return List.of(model(name, ""), model(name, "_glow"));
    }

    @Override
    public void render(T be, float partialTick, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        BlockState state = be.getBlockState();
        if (!state.getValue(MachineHeartBlock.FORMED)) return;
        Direction facing = state.getValue(MachineHeartBlock.FACING);
        boolean lit = state.getValue(MachineHeartBlock.LIT);
        Rotation rotation = Multiblock.rotation(facing);
        int packed = light(be.getLevel(), be.getBlockPos(), facing);
        pose.pushPose();
        pose.translate(0.5, 0, 0.5);
        pose.mulPose(Axis.YP.rotationDegrees(180 - facing.toYRot()));
        pose.translate(-hx, 0, -hz);
        pose.pushPose();
        pose.translate(ox, oy, oz);
        pose.scale(scale, scale, scale);
        VertexConsumer cutout = buffers.getBuffer(RenderType.cutout());
        draw(pose, cutout, main, packed, rotation, true);
        if (lit) draw(pose, cutout, glow, LightTexture.FULL_BRIGHT, rotation, false);
        pose.popPose();
        pose.scale(1 / 16f, 1 / 16f, 1 / 16f);
        extra(be, partialTick, pose, buffers, packed, rotation);
        pose.popPose();
    }

    @Override
    public net.minecraft.world.phys.AABB getRenderBoundingBox(T be) {
        var box = be.renderBox();
        return box != null ? box : BlockEntityRenderer.super.getRenderBoundingBox(be);
    }

    @Override
    public int getViewDistance() {
        return 128;
    }

    /** Moving or changing parts, drawn in pixels of the structure. */
    protected void extra(T be, float partialTick, PoseStack pose, MultiBufferSource buffers, int light, Rotation rotation) {}

    protected static void draw(PoseStack pose, VertexConsumer consumer, ModelResourceLocation location, int light, Rotation rotation,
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

    /** Light of the air in front of the machine and above the heart, whichever is brighter. */
    static int light(Level level, BlockPos heart, Direction facing) {
        if (level == null) return LightTexture.FULL_BRIGHT;
        int a = LevelRenderer.getLightColor(level, heart.above());
        int b = LevelRenderer.getLightColor(level, heart.relative(facing));
        return LightTexture.pack(Math.max(LightTexture.block(a), LightTexture.block(b)), Math.max(LightTexture.sky(a), LightTexture.sky(b)));
    }

    public static TextureAtlasSprite sprite(String id) {
        return Minecraft.getInstance().getTextureAtlas(InventoryMenu.BLOCK_ATLAS).apply(ResourceLocation.parse(id));
    }

    /**
     * An upward face from (x0, z0) to (x1, z1) at height y, tiled with the sprite every 16 pixels like a real block
     * top, tinted by shade.
     */
    public static void top(PoseStack pose, VertexConsumer vc, float x0, float z0, float x1, float z1, float y, TextureAtlasSprite s,
                           float shade, int light) {
        for (float tx = x0; tx < x1; tx += 16) {
            for (float tz = z0; tz < z1; tz += 16) {
                float ex = Math.min(x1, tx + 16), ez = Math.min(z1, tz + 16);
                float u0 = s.getU(0), u1 = s.getU((ex - tx) / 16f), v0 = s.getV(0), v1 = s.getV((ez - tz) / 16f);
                var p = pose.last();
                vc.addVertex(p, tx, y, tz).setColor(shade, shade, shade, 1f).setUv(u0, v0).setOverlay(OverlayTexture.NO_OVERLAY).setLight(light).setNormal(p, 0, 1, 0);
                vc.addVertex(p, tx, y, ez).setColor(shade, shade, shade, 1f).setUv(u0, v1).setOverlay(OverlayTexture.NO_OVERLAY).setLight(light).setNormal(p, 0, 1, 0);
                vc.addVertex(p, ex, y, ez).setColor(shade, shade, shade, 1f).setUv(u1, v1).setOverlay(OverlayTexture.NO_OVERLAY).setLight(light).setNormal(p, 0, 1, 0);
                vc.addVertex(p, ex, y, tz).setColor(shade, shade, shade, 1f).setUv(u1, v0).setOverlay(OverlayTexture.NO_OVERLAY).setLight(light).setNormal(p, 0, 1, 0);
            }
        }
    }

    /** A face looking north (towards -z) from (x0, y0) to (x1, y1) at depth z, the sprite's top-left corner mapped to it. */
    public static void north(PoseStack pose, VertexConsumer vc, float x0, float y0, float x1, float y1, float z, TextureAtlasSprite s,
                             float r, float g, float b, int light) {
        var p = pose.last();
        float u0 = s.getU(0), u1 = s.getU((x1 - x0) / 16f), v0 = s.getV(0), v1 = s.getV((y1 - y0) / 16f);
        vc.addVertex(p, x1, y0, z).setColor(r, g, b, 1f).setUv(u0, v1).setOverlay(OverlayTexture.NO_OVERLAY).setLight(light).setNormal(p, 0, 0, -1);
        vc.addVertex(p, x0, y0, z).setColor(r, g, b, 1f).setUv(u1, v1).setOverlay(OverlayTexture.NO_OVERLAY).setLight(light).setNormal(p, 0, 0, -1);
        vc.addVertex(p, x0, y1, z).setColor(r, g, b, 1f).setUv(u1, v0).setOverlay(OverlayTexture.NO_OVERLAY).setLight(light).setNormal(p, 0, 0, -1);
        vc.addVertex(p, x1, y1, z).setColor(r, g, b, 1f).setUv(u0, v0).setOverlay(OverlayTexture.NO_OVERLAY).setLight(light).setNormal(p, 0, 0, -1);
    }
}
