package dev.frostbound.escalation.client.underfrost;

import com.mojang.blaze3d.shaders.FogShape;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.underfrost.Underfrost;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.FogRenderer;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.util.Mth;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.material.FogType;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.ViewportEvent;

/**
 * Fog of the Underfrost: thick and turquoise over the nitrogen, lighter in the crystal forest, thinnest on the peaks,
 * a white-out over the ice hummocks.
 * Distances ease towards the biome under the camera so walking between biomes does not pop.
 */
final class UnderfrostFog {
    private static final ResourceKey<Biome> SEA = key("nitrogen_sea");
    private static final ResourceKey<Biome> WASTES = key("nitrogen_wastes");
    private static final ResourceKey<Biome> FOREST = key("crystal_forest");
    private static final ResourceKey<Biome> PEAKS = key("dragon_peaks");
    private static final ResourceKey<Biome> HUMMOCKS = key("ice_hummocks");
    private static final ResourceKey<Biome> SOUL_VALLEY = key("frozen_soul_valley");

    private static float near = -1f;
    private static float far = -1f;
    private static float lastNear = -1f;
    private static float lastFar = -1f;

    private UnderfrostFog() {}

    private static ResourceKey<Biome> key(String name) {
        return ResourceKey.create(Registries.BIOME, FrostEscalation.id(name));
    }

    static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || mc.player == null || !Underfrost.is(mc.level)) {
            near = far = -1f;
            return;
        }
        Holder<Biome> biome = mc.level.getBiome(mc.player.blockPosition());
        float targetNear;
        float targetFar;
        if (biome.is(SEA)) {
            targetNear = 10f;
            targetFar = 120f;
        } else if (biome.is(WASTES)) {
            targetNear = 12f;
            targetFar = 128f;
        } else if (biome.is(FOREST)) {
            targetNear = 18f;
            targetFar = 150f;
        } else if (biome.is(PEAKS)) {
            targetNear = 28f;
            targetFar = 190f;
        } else if (biome.is(HUMMOCKS)) {
            // White-out over the pack ice: the thickest fog, you see the next ridge and not much more.
            targetNear = 6f;
            targetFar = 90f;
        } else if (biome.is(SOUL_VALLEY)) {
            targetNear = 8f;
            targetFar = 110f;
        } else {
            targetNear = 12f;
            targetFar = 100f;
        }
        lastNear = near;
        lastFar = far;
        if (near < 0f) {
            near = targetNear;
            far = targetFar;
            lastNear = near;
            lastFar = far;
        } else {
            near += (targetNear - near) * 0.02f;
            far += (targetFar - far) * 0.02f;
        }
    }

    static void onRenderFog(ViewportEvent.RenderFog event) {
        if (far < 0f || event.getMode() != FogRenderer.FogMode.FOG_TERRAIN || event.getType() != FogType.NONE) return;
        float pt = (float) event.getPartialTick();
        float n = Mth.lerp(pt, lastNear < 0 ? near : lastNear, near);
        float f = Mth.lerp(pt, lastFar < 0 ? far : lastFar, far);
        float limit = event.getFarPlaneDistance();
        event.setNearPlaneDistance(Math.min(n, limit * 0.8f));
        event.setFarPlaneDistance(Math.min(f, limit));
        event.setFogShape(FogShape.SPHERE);
        event.setCanceled(true);
    }
}
