package dev.frostbound.escalation.client;

import org.joml.Vector3f;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.BufferUploader;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.MeshData;
import com.mojang.blaze3d.vertex.Tesselator;
import com.mojang.blaze3d.vertex.VertexFormat;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.DimensionSpecialEffects;
import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Overworld sky effects with a blizzard twist: wind-driven snow walls replace vanilla snowfall during a blizzard, and
 * at night firelight turns warmer against colder moonlight (violet during a Frost Night).
 */
final class BlizzardEffects extends DimensionSpecialEffects.OverworldEffects {
    private static final ResourceLocation SNOW = FrostEscalation.id("textures/environment/blizzard_snow.png");
    /** Fall speed of the snow walls in blocks per tick: about 3.5 blocks a second (vanilla snow: 0.16). */
    private static final float FALL = 0.17f;

    private final float[] sizeX = new float[1024];
    private final float[] sizeZ = new float[1024];

    BlizzardEffects() {
        // Same layout as LevelRenderer: each column's quad faces the camera.
        for (int i = 0; i < 32; i++) {
            for (int j = 0; j < 32; j++) {
                float dx = j - 16;
                float dz = i - 16;
                float len = Mth.sqrt(dx * dx + dz * dz);
                sizeX[i << 5 | j] = -dz / len;
                sizeZ[i << 5 | j] = dx / len;
            }
        }
    }

    @Override
    public boolean renderSnowAndRain(ClientLevel level, int ticks, float partialTick, LightTexture lightTexture, double camX, double camY, double camZ) {
        if (level.dimension() != Level.OVERWORLD || !ClientConfig.SNOW_WALLS.get()) return false;
        float storm = BlizzardFx.intensity(partialTick);
        if (storm <= 0f) return false;

        lightTexture.turnOnLightLayer();
        int cx = Mth.floor(camX);
        int cy = Mth.floor(camY);
        int cz = Mth.floor(camZ);
        int radius = Minecraft.useFancyGraphics() ? 10 : 5;
        RenderSystem.disableCull();
        RenderSystem.enableBlend();
        RenderSystem.enableDepthTest();
        RenderSystem.depthMask(Minecraft.useShaderTransparency());
        RenderSystem.setShader(GameRenderer::getParticleShader);
        RenderSystem.setShaderTexture(0, SNOW);
        BufferBuilder buffer = Tesselator.getInstance().begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.PARTICLE);

        double time = ticks + partialTick;
        double windX = BlizzardFx.windX();
        double windZ = BlizzardFx.windZ();
        float density = storm * (float) Math.min(1.0, 0.75 + 0.35 * BlizzardFx.gust());
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (int z = cz - radius; z <= cz + radius; z++) {
            for (int x = cx - radius; x <= cx + radius; x++) {
                pos.set(x, camY, z);
                if (!level.getBiome(pos).value().hasPrecipitation()) continue;
                int surface = level.getHeight(Heightmap.Types.MOTION_BLOCKING, x, z);
                int bottom = Math.max(cy - radius, surface);
                int top = Math.max(cy + radius, surface);
                if (bottom == top) continue;

                int idx = (z - cz + 16) * 32 + x - cx + 16;
                double ax = sizeX[idx];
                double az = sizeZ[idx];
                RandomSource random = RandomSource.create((long) (x * x * 3121 + x * 45238971 ^ z * z * 418711 + z * 13761));
                // V runs down the wall (4 blocks per texture); U runs along the quad, which is one block wide.
                // Scrolling U by the wind component along the quad makes every column drift downwind: slanted streams.
                float v = (float) ((time * FALL * 0.25 * (1.0 + random.nextFloat() * 0.35)) % 1.0) + random.nextFloat();
                float u = (float) (-(time * (windX * ax + windZ * az)) % 1.0) + random.nextFloat();
                double dx = x + 0.5 - camX;
                double dz = z + 0.5 - camZ;
                float dist = (float) Math.sqrt(dx * dx + dz * dz) / radius;
                float alpha = ((1f - dist * dist) * 0.3f + 0.5f) * density;
                pos.set(x, Math.max(surface, cy), z);
                int light = LevelRenderer.getLightColor(level, pos);
                int sky = (light >> 16 & 0xFFFF) * 3 + 240 >> 2;
                int block = (light & 0xFFFF) * 3 + 240 >> 2;
                float x0 = (float) (x - camX - ax * 0.5 + 0.5);
                float x1 = (float) (x - camX + ax * 0.5 + 0.5);
                float z0 = (float) (z - camZ - az * 0.5 + 0.5);
                float z1 = (float) (z - camZ + az * 0.5 + 0.5);
                float yTop = (float) (top - camY);
                float yBottom = (float) (bottom - camY);
                float vTop = -top * 0.25f - v;
                float vBottom = -bottom * 0.25f - v;
                buffer.addVertex(x0, yTop, z0).setUv(u, vTop).setColor(0.92f, 0.96f, 1f, alpha).setUv2(block, sky);
                buffer.addVertex(x1, yTop, z1).setUv(u + 1f, vTop).setColor(0.92f, 0.96f, 1f, alpha).setUv2(block, sky);
                buffer.addVertex(x1, yBottom, z1).setUv(u + 1f, vBottom).setColor(0.92f, 0.96f, 1f, alpha).setUv2(block, sky);
                buffer.addVertex(x0, yBottom, z0).setUv(u, vBottom).setColor(0.92f, 0.96f, 1f, alpha).setUv2(block, sky);
            }
        }
        MeshData mesh = buffer.build();
        if (mesh != null) BufferUploader.drawWithShader(mesh);
        RenderSystem.enableCull();
        RenderSystem.disableBlend();
        lightTexture.turnOffLightLayer();
        return true;
    }

    @Override
    public void adjustLightmapColors(ClientLevel level, float partialTicks, float skyDarken, float blockLightRedFlicker, float skyLight,
                                     int pixelX, int pixelY, Vector3f colors) {
        if (level.dimension() != Level.OVERWORLD) return;
        float siege = BlizzardFx.siege(partialTicks);
        float mood = Math.max(BlizzardFx.intensity(partialTicks), siege) * (1f - BlizzardFx.daylight(level, partialTicks));
        if (mood <= 0f) return;
        float block = pixelX / 15f;
        float sky = pixelY / 15f;
        // Firelight: warmer, the one cosy thing in the storm.
        float warm = mood * block * block * (1f - 0.5f * sky);
        // Moonlit snow: colder; blue-violet during a Frost Night.
        float cold = mood * sky * (1f - block);
        colors.set(colors.x * (1f + 0.10f * warm) * (1f - 0.12f * cold + 0.08f * siege * cold),
                colors.y * (1f - 0.08f * warm) * (1f - 0.06f * cold - 0.04f * siege * cold),
                colors.z * (1f - 0.30f * warm) * (1f + 0.10f * cold));
    }
}
