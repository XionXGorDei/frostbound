package dev.frostbound.escalation.client.underfrost;

import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.BufferUploader;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.MeshData;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.Tesselator;
import com.mojang.blaze3d.vertex.VertexBuffer;
import com.mojang.blaze3d.vertex.VertexFormat;

import net.minecraft.client.Camera;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.DimensionSpecialEffects;
import net.minecraft.client.renderer.FogRenderer;
import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.material.FogType;
import net.minecraft.world.phys.Vec3;

/**
 * Sky of the Underfrost: an endless polar night. A dark dome that melts into the biome fog at the horizon, cold stars
 * and slowly swaying aurora curtains (green and violet). No sun, moon or clouds; the moonlit snow look comes from
 * {@link #adjustLightmapColors}.
 */
final class UnderfrostSky extends DimensionSpecialEffects {
    private static final float R = 100f;
    private static final float[][] AURORA = {
            // r, g, b, base elevation (deg), height (deg), azimuth speed, phase
            {0.36f, 0.95f, 0.71f, 34f, 13f, 0.010f, 0.0f},
            {0.62f, 0.52f, 1.00f, 46f, 9f, -0.007f, 2.1f},
            {0.40f, 0.88f, 0.95f, 27f, 7f, 0.013f, 4.2f},
    };

    private VertexBuffer stars;

    UnderfrostSky() {
        super(Float.NaN, true, SkyType.NONE, false, false);
    }

    @Override
    public Vec3 getBrightnessDependentFogColor(Vec3 fogColor, float brightness) {
        return fogColor.scale(0.85);
    }

    @Override
    public boolean isFoggyAt(int x, int y) {
        return false;
    }

    @Override
    public float[] getSunriseColor(float timeOfDay, float partialTicks) {
        return null;
    }

    @Override
    public boolean renderClouds(ClientLevel level, int ticks, float partialTick, PoseStack poseStack, double camX, double camY, double camZ,
                                Matrix4f modelViewMatrix, Matrix4f projectionMatrix) {
        return true;
    }

    @Override
    public boolean renderSky(ClientLevel level, int ticks, float partialTick, Matrix4f modelViewMatrix, Camera camera, Matrix4f projectionMatrix,
                             boolean isFoggy, Runnable setupFog) {
        if (camera.getFluidInCamera() != FogType.NONE) return true;
        FogRenderer.levelFogColor();
        float[] fog = RenderSystem.getShaderFogColor();
        PoseStack pose = new PoseStack();
        pose.mulPose(modelViewMatrix);
        Matrix4f matrix = pose.last().pose();

        RenderSystem.setShaderFogStart(Float.MAX_VALUE);
        RenderSystem.depthMask(false);
        RenderSystem.disableCull();
        RenderSystem.setShader(GameRenderer::getPositionColorShader);
        RenderSystem.setShaderColor(1f, 1f, 1f, 1f);
        drawDome(matrix, fog);

        RenderSystem.enableBlend();
        RenderSystem.blendFunc(GlStateManager.SourceFactor.SRC_ALPHA, GlStateManager.DestFactor.ONE);
        drawStars(pose, projectionMatrix);
        float time = (ticks + partialTick) / 20f;
        RenderSystem.setShader(GameRenderer::getPositionColorShader);
        for (float[] band : AURORA) drawAurora(matrix, band, time);

        RenderSystem.defaultBlendFunc();
        RenderSystem.disableBlend();
        RenderSystem.setShaderColor(1f, 1f, 1f, 1f);
        RenderSystem.enableCull();
        RenderSystem.depthMask(true);
        setupFog.run();
        return true;
    }

    /** Latitude rings from below the horizon to the zenith: fog colour at the horizon, deep navy overhead. */
    private static void drawDome(Matrix4f matrix, float[] fog) {
        BufferBuilder buffer = Tesselator.getInstance().begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.POSITION_COLOR);
        float[] rings = {-30f, -5f, 0f, 6f, 15f, 30f, 50f, 70f, 90f};
        int segments = 24;
        for (int r = 0; r < rings.length - 1; r++) {
            float e0 = rings[r] * Mth.DEG_TO_RAD;
            float e1 = rings[r + 1] * Mth.DEG_TO_RAD;
            for (int s = 0; s < segments; s++) {
                float a0 = s * Mth.TWO_PI / segments;
                float a1 = (s + 1) * Mth.TWO_PI / segments;
                vertex(buffer, matrix, a0, e0, fog);
                vertex(buffer, matrix, a0, e1, fog);
                vertex(buffer, matrix, a1, e1, fog);
                vertex(buffer, matrix, a1, e0, fog);
            }
        }
        draw(buffer);
    }

    private static void vertex(BufferBuilder buffer, Matrix4f matrix, float azimuth, float elevation, float[] fog) {
        float y = Mth.sin(elevation);
        float h = Mth.cos(elevation);
        // 0 at and below the horizon, 1 at the zenith; the fog colour fades out quickly above the horizon.
        float t = Mth.clamp(y, 0f, 1f);
        float k = (float) Math.pow(t, 0.45);
        float r = Mth.lerp(k, fog[0], 0.020f);
        float g = Mth.lerp(k, fog[1], 0.031f);
        float b = Mth.lerp(k, fog[2], 0.072f);
        buffer.addVertex(matrix, Mth.cos(azimuth) * h * R, y * R, Mth.sin(azimuth) * h * R).setColor(r, g, b, 1f);
    }

    private void drawStars(PoseStack pose, Matrix4f projection) {
        if (stars == null) {
            stars = new VertexBuffer(VertexBuffer.Usage.STATIC);
            stars.bind();
            stars.upload(buildStars());
            VertexBuffer.unbind();
        }
        RenderSystem.setShaderColor(0.78f, 0.86f, 1.0f, 0.85f);
        stars.bind();
        stars.drawWithShader(pose.last().pose(), projection, GameRenderer.getPositionShader());
        VertexBuffer.unbind();
    }

    private static MeshData buildStars() {
        RandomSource random = RandomSource.create(77231L);
        BufferBuilder buffer = Tesselator.getInstance().begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.POSITION);
        for (int i = 0; i < 2200; i++) {
            float x = random.nextFloat() * 2f - 1f;
            float y = random.nextFloat() * 1.2f - 0.2f;
            float z = random.nextFloat() * 2f - 1f;
            float size = 0.12f + random.nextFloat() * 0.14f;
            float len = Mth.lengthSquared(x, y, z);
            if (len <= 0.01f || len >= 1f) continue;
            Vector3f dir = new Vector3f(x, y, z).normalize(R);
            float spin = (float) (random.nextDouble() * Math.PI * 2.0);
            Quaternionf q = new Quaternionf().rotateTo(new Vector3f(0f, 0f, -1f), dir).rotateZ(spin);
            buffer.addVertex(new Vector3f(dir).add(new Vector3f(size, -size, 0f).rotate(q)));
            buffer.addVertex(new Vector3f(dir).add(new Vector3f(size, size, 0f).rotate(q)));
            buffer.addVertex(new Vector3f(dir).add(new Vector3f(-size, size, 0f).rotate(q)));
            buffer.addVertex(new Vector3f(dir).add(new Vector3f(-size, -size, 0f).rotate(q)));
        }
        return buffer.buildOrThrow();
    }

    /** One curtain: a ring of vertical quads, bright along the lower edge, fading upward, rippling over time. */
    private static void drawAurora(Matrix4f matrix, float[] band, float time) {
        BufferBuilder buffer = Tesselator.getInstance().begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.POSITION_COLOR);
        int segments = 120;
        float drift = time * band[5];
        for (int s = 0; s < segments; s++) {
            float u0 = (float) s / segments;
            float u1 = (float) (s + 1) / segments;
            addCurtain(buffer, matrix, band, u0, u1, drift, time);
        }
        draw(buffer);
    }

    private static void addCurtain(BufferBuilder buffer, Matrix4f matrix, float[] band, float u0, float u1, float drift, float time) {
        float[] p0 = curtainPoint(band, u0, drift, time);
        float[] p1 = curtainPoint(band, u1, drift, time);
        // p = {azimuth, base elevation, top elevation, brightness}
        curtainVertex(buffer, matrix, band, p0[0], p0[1], p0[3]);
        curtainVertex(buffer, matrix, band, p0[0], p0[2], 0f);
        curtainVertex(buffer, matrix, band, p1[0], p1[2], 0f);
        curtainVertex(buffer, matrix, band, p1[0], p1[1], p1[3]);
    }

    private static float[] curtainPoint(float[] band, float u, float drift, float time) {
        float phase = band[6];
        float azimuth = (u + drift) * Mth.TWO_PI;
        float wave = Mth.sin(u * Mth.TWO_PI * 3f + phase + time * 0.05f) * 6f + Mth.sin(u * Mth.TWO_PI * 7f + phase * 2f - time * 0.08f) * 2.5f;
        float base = (band[3] + wave) * Mth.DEG_TO_RAD;
        float height = band[4] * (0.7f + 0.3f * Mth.sin(u * Mth.TWO_PI * 5f + time * 0.11f + phase));
        float top = base + height * Mth.DEG_TO_RAD;
        // Folds of the curtain: brightness ripples along it and breathes slowly.
        float fold = 0.55f + 0.45f * Mth.sin(u * Mth.TWO_PI * 11f + time * 0.6f + phase);
        float breath = 0.75f + 0.25f * Mth.sin(time * 0.17f + phase);
        float fade = Mth.clamp(Mth.sin(u * Mth.TWO_PI * 2f + phase) * 0.5f + 0.6f, 0f, 1f);
        return new float[]{azimuth, base, top, 0.62f * fold * breath * fade};
    }

    private static void curtainVertex(BufferBuilder buffer, Matrix4f matrix, float[] band, float azimuth, float elevation, float alpha) {
        float y = Mth.sin(elevation) * R * 0.98f;
        float h = Mth.cos(elevation) * R * 0.98f;
        buffer.addVertex(matrix, Mth.cos(azimuth) * h, y, Mth.sin(azimuth) * h).setColor(band[0], band[1], band[2], alpha);
    }

    private static void draw(BufferBuilder buffer) {
        MeshData mesh = buffer.build();
        if (mesh != null) BufferUploader.drawWithShader(mesh);
    }

    @Override
    public void adjustLightmapColors(ClientLevel level, float partialTicks, float skyDarken, float blockLightRedFlicker, float skyLight,
                                     int pixelX, int pixelY, Vector3f colors) {
        // Moonlit snow: open ground gets a cool blue light, firelight stays warm.
        float sky = pixelY / 15f;
        float block = pixelX / 15f;
        float moon = sky * sky * (1f - 0.6f * block);
        colors.set(Math.min(1f, colors.x + 0.05f * moon), Math.min(1f, colors.y + 0.09f * moon), Math.min(1f, colors.z + 0.17f * moon));
    }
}
