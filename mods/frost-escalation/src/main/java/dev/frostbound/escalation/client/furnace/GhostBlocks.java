package dev.frostbound.escalation.client.furnace;

import java.util.ArrayList;
import java.util.List;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;

import dev.frostbound.escalation.furnace.PartKind;
import dev.frostbound.escalation.net.FurnaceGhostsPayload;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.RenderLevelStageEvent;
import net.neoforged.neoforge.client.model.data.ModelData;

/** Pale blue see-through blocks where the furnace still lacks a part, for a few seconds after clicking its heart. */
public final class GhostBlocks {
    private record Ghost(BlockPos pos, BlockState state) {}

    private static final List<Ghost> GHOSTS = new ArrayList<>();
    private static long until;

    private GhostBlocks() {}

    public static void show(FurnaceGhostsPayload payload) {
        GHOSTS.clear();
        PartKind[] kinds = PartKind.values();
        for (int i = 0; i < payload.positions().size() && i < payload.kinds().size(); i++) {
            int k = payload.kinds().get(i);
            if (k < 0 || k >= kinds.length) continue;
            GHOSTS.add(new Ghost(payload.positions().get(i), kinds[k].block().defaultBlockState()));
        }
        var level = Minecraft.getInstance().level;
        until = level == null ? 0 : level.getGameTime() + payload.ticks();
    }

    /** Ghosts of any machine: block state ids from the server. */
    public static void show(dev.frostbound.escalation.net.MachineGhostsPayload payload) {
        GHOSTS.clear();
        for (int i = 0; i < payload.positions().size() && i < payload.states().size(); i++) {
            BlockState state = net.minecraft.world.level.block.Block.stateById(payload.states().get(i));
            if (!state.isAir()) GHOSTS.add(new Ghost(payload.positions().get(i), state));
        }
        var level = Minecraft.getInstance().level;
        until = level == null ? 0 : level.getGameTime() + payload.ticks();
    }

    public static void clear() {
        GHOSTS.clear();
    }

    static void render(RenderLevelStageEvent event) {
        if (event.getStage() != RenderLevelStageEvent.Stage.AFTER_TRANSLUCENT_BLOCKS || GHOSTS.isEmpty()) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || mc.level.getGameTime() > until) {
            GHOSTS.clear();
            return;
        }
        // breathe gently so they read as hints, not blocks
        float alpha = 0.35f + 0.15f * Mth.sin((mc.level.getGameTime() + event.getPartialTick().getGameTimeDeltaPartialTick(false)) * 0.25f);
        Camera camera = event.getCamera();
        Vec3 cam = camera.getPosition();
        PoseStack pose = event.getPoseStack();
        MultiBufferSource.BufferSource buffers = mc.renderBuffers().bufferSource();
        VertexConsumer consumer = buffers.getBuffer(RenderType.translucent());
        RandomSource random = RandomSource.create();
        for (Ghost g : GHOSTS) {
            BakedModel model = mc.getBlockRenderer().getBlockModel(g.state());
            pose.pushPose();
            pose.translate(g.pos().getX() - cam.x, g.pos().getY() - cam.y, g.pos().getZ() - cam.z);
            // a hair smaller, so the ghost never fights with a neighbouring block face
            pose.translate(0.5, 0.5, 0.5);
            pose.scale(0.98f, 0.98f, 0.98f);
            pose.translate(-0.5, -0.5, -0.5);
            for (Direction side : Direction.values()) put(pose, consumer, model.getQuads(g.state(), side, random, ModelData.EMPTY, null), alpha);
            put(pose, consumer, model.getQuads(g.state(), null, random, ModelData.EMPTY, null), alpha);
            pose.popPose();
        }
        buffers.endBatch(RenderType.translucent());
    }

    private static void put(PoseStack pose, VertexConsumer consumer, List<BakedQuad> quads, float alpha) {
        int[] lights = {LightTexture.FULL_BRIGHT, LightTexture.FULL_BRIGHT, LightTexture.FULL_BRIGHT, LightTexture.FULL_BRIGHT};
        float[] bright = {1f, 1f, 1f, 1f};
        for (BakedQuad quad : quads) {
            consumer.putBulkData(pose.last(), quad, bright, 0.55f, 0.8f, 1f, alpha, lights, OverlayTexture.NO_OVERLAY, false);
        }
    }
}
