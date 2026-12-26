package dev.frostbound.escalation.client.furnace;

import java.util.ArrayList;
import java.util.List;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.furnace.FurnaceHeartBlock;
import dev.frostbound.escalation.furnace.FurnacePattern;
import dev.frostbound.escalation.furnace.SettlementFurnaceBlockEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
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
 * Draws the formed furnace as one machine from the models written by tools/furnace_model.py. They are stored at half
 * size around an offset (vanilla elements must stay within -16..32), so the pose undoes that: move to the corner of
 * the structure, turn to the facing, shift by the offset, scale by two.
 */
public class SettlementFurnaceRenderer implements BlockEntityRenderer<SettlementFurnaceBlockEntity> {
    private static final ModelResourceLocation[] TIERS = {model("t1"), model("t2"), model("t3")};
    private static final ModelResourceLocation[] GLOW = {model("t1_glow"), model("t2_glow"), model("t3_glow")};
    private static final ModelResourceLocation SNOW = model("snow");
    private static final ModelResourceLocation NEEDLE = model("needle");
    static final List<ModelResourceLocation> MODELS = all();
    /** Vanilla block shading by face: down, up, north, south, west, east. */
    private static final float[] SHADE = {0.5f, 1.0f, 0.8f, 0.8f, 0.6f, 0.6f};
    /** Gauge pivot in model units / 16 (furnace_model.GAUGE_PIVOT stored at half size around OFFSET). */
    private static final float PIVOT_X = (float) ((24 - 16 * (1 + Math.sqrt(2)) / 2 - 1.6 - 16) / 2 / 16);
    private static final float PIVOT_Y = (float) ((31.0 - 32.0) / 2 / 16);
    private static final float PIVOT_Z = (float) ((24.0 - 16.0) / 2 / 16);

    public SettlementFurnaceRenderer(BlockEntityRendererProvider.Context context) {}

    private static ModelResourceLocation model(String name) {
        return ModelResourceLocation.standalone(FrostEscalation.id("block/settlement_furnace/" + name));
    }

    private static List<ModelResourceLocation> all() {
        List<ModelResourceLocation> list = new ArrayList<>(List.of(TIERS));
        list.addAll(List.of(GLOW));
        list.add(SNOW);
        list.add(NEEDLE);
        return List.copyOf(list);
    }

    @Override
    public void render(SettlementFurnaceBlockEntity be, float partialTick, PoseStack pose, MultiBufferSource buffers, int light, int overlay) {
        BlockState state = be.getBlockState();
        if (!state.getValue(FurnaceHeartBlock.FORMED)) return;
        Direction facing = state.getValue(FurnaceHeartBlock.FACING);
        int tier = Mth.clamp(be.tier(), 1, 3);
        boolean lit = state.getValue(FurnaceHeartBlock.LIT);
        Rotation rotation = FurnacePattern.rotation(facing);
        int packed = light(be.getLevel(), be.getBlockPos(), facing);

        pose.pushPose();
        pose.translate(0.5, 0, 0.5);
        pose.mulPose(Axis.YP.rotationDegrees(180 - facing.toYRot()));
        pose.translate(-1.5, -1, -0.5);
        pose.translate(1, 2, 1);
        pose.scale(2, 2, 2);
        VertexConsumer cutout = buffers.getBuffer(RenderType.cutout());
        draw(pose, cutout, TIERS[tier - 1], packed, rotation, true);
        if (lit) draw(pose, cutout, GLOW[tier - 1], LightTexture.FULL_BRIGHT, rotation, false);
        if (be.snowy() && !lit) draw(pose, cutout, SNOW, packed, rotation, true);

        // the gauge needle shows the air of the room: up at +5 C, a third of a turn either way at -30 / +40
        double c = be.hasRoom() && !Double.isNaN(be.roomCelsius()) ? be.roomCelsius() : be.outsideCelsius();
        float angle = (float) Mth.clamp((c - 5) / 35 * 120, -135, 135);
        pose.pushPose();
        pose.translate(PIVOT_X, PIVOT_Y, PIVOT_Z);
        pose.mulPose(Axis.XP.rotationDegrees(angle));
        pose.translate(-PIVOT_X, -PIVOT_Y, -PIVOT_Z);
        draw(pose, cutout, NEEDLE, packed, rotation, false);
        pose.popPose();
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
            // shade by the direction the face has in the world, after turning the furnace
            float s = shade && quad.isShade() ? SHADE[rotation.rotate(quad.getDirection()).ordinal()] : 1f;
            consumer.putBulkData(pose.last(), quad, new float[] {s, s, s, s}, 1f, 1f, 1f, 1f, lights, OverlayTexture.NO_OVERLAY, false);
        }
    }

    /** Light of the air in front of the furnace and at the heart, whichever is brighter. */
    private static int light(Level level, BlockPos heart, Direction facing) {
        if (level == null) return LightTexture.FULL_BRIGHT;
        int a = LevelRenderer.getLightColor(level, heart);
        int b = LevelRenderer.getLightColor(level, heart.relative(facing));
        return LightTexture.pack(Math.max(LightTexture.block(a), LightTexture.block(b)), Math.max(LightTexture.sky(a), LightTexture.sky(b)));
    }

    @Override
    public AABB getRenderBoundingBox(SettlementFurnaceBlockEntity be) {
        return be.renderBox();
    }

    @Override
    public int getViewDistance() {
        return 128;
    }
}
