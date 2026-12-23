package dev.frostbound.escalation.client;

import com.mojang.blaze3d.shaders.FogShape;

import dev.frostbound.escalation.weather.Wind;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.FogRenderer;
import net.minecraft.core.BlockPos;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.material.FogType;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.ViewportEvent;

/**
 * Client-side blizzard and Frost Night state shared by the fog, particles, snow walls, frost overlay and wind sound.
 * Everything eases in and out, so weather changes never pop.
 */
public final class BlizzardFx {
    private static final float[] DAY_FOG = {0.769f, 0.824f, 0.886f};   // #C4D2E2 whitish-blue haze
    private static final float[] NIGHT_FOG = {0.106f, 0.141f, 0.220f}; // #1B2438 deep navy
    private static final float[] SIEGE_FOG = {0.149f, 0.118f, 0.251f}; // #261E40 Frost Night violet

    /** 0..1, how much blizzard there is; takes ~8 s to build up or die down. */
    private static float intensity, intensityPrev;
    /** 0..1, share of open sky around the camera: 1 outdoors, partial under a canopy, 0 indoors. */
    private static float exposure, exposurePrev, exposureTarget;
    /** 0..1, Frost Night atmosphere. */
    private static float siege, siegePrev;
    private static double gust;
    private static double windX, windZ;

    private BlizzardFx() {}

    public static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        intensityPrev = intensity;
        exposurePrev = exposure;
        siegePrev = siege;
        ClientLevel level = mc.level;
        boolean overworld = level != null && mc.player != null && level.dimension() == Level.OVERWORLD;
        intensity = approach(intensity, overworld && ClientState.stormy() ? 1f : 0f, 1f / 160f);
        boolean frostNight = overworld && ClientState.nightActive && ClientConfig.FROST_NIGHT_ATMOSPHERE.get();
        siege = approach(siege, frostNight ? 1f : 0f, 1f / 200f);
        if (overworld) {
            Vec3 cam = mc.gameRenderer.getMainCamera().getPosition();
            if (level.getGameTime() % 5 == 0) exposureTarget = openSky(level, cam);
            exposure = approach(exposure, exposureTarget, 1f / 60f);

            double time = level.getGameTime();
            gust = Wind.gust(ClientState.day, time);
            double angle = Wind.angle(ClientState.day, time);
            double speed = Wind.speed(gust);
            windX = Math.cos(angle) * speed;
            windZ = Math.sin(angle) * speed;

            if (!mc.isPaused()) {
                if (intensity > 0f) BlizzardEmitter.tick(mc, level, cam, intensity);
                BlizzardEmitter.tickBreath(mc, level, cam);
            }
        } else {
            exposure = exposureTarget = 0f;
        }
        FrostOverlay.tick(mc.player);
        WindSound.tick(mc);
    }

    public static void reset() {
        intensity = intensityPrev = exposure = exposurePrev = exposureTarget = siege = siegePrev = 0f;
    }

    /**
     * How open the camera is to the storm: open sky in a 3x3 grid around it (3 blocks apart), or sky light leaking in
     * sideways. An open shelter keeps the storm outside in view (sky light 13-14); a closed house shuts it out.
     */
    private static float openSky(ClientLevel level, Vec3 cam) {
        int open = 0;
        for (int dx = -1; dx <= 1; dx++) {
            for (int dz = -1; dz <= 1; dz++) {
                int x = Mth.floor(cam.x) + dx * 3;
                int z = Mth.floor(cam.z) + dz * 3;
                if (cam.y >= level.getHeight(Heightmap.Types.MOTION_BLOCKING, x, z)) open++;
            }
        }
        float skyLight = level.getBrightness(LightLayer.SKY, BlockPos.containing(cam));
        return Math.max(open / 9f, Mth.clamp((skyLight - 7f) / 7f, 0f, 1f));
    }

    private static float approach(float value, float target, float step) {
        return value + Mth.clamp(target - value, -step, step);
    }

    public static float intensity() {
        return intensity;
    }

    public static float intensity(float partialTick) {
        return Mth.lerp(partialTick, intensityPrev, intensity);
    }

    /** Blizzard strength where the camera is: full outdoors, fading under roofs. */
    public static float storm(float partialTick) {
        return intensity(partialTick) * Mth.lerp(partialTick, exposurePrev, exposure);
    }

    public static float siege() {
        return siege;
    }

    public static float siege(float partialTick) {
        return Mth.lerp(partialTick, siegePrev, siege);
    }

    public static double gust() {
        return gust;
    }

    /** Wind velocity in blocks per tick. */
    public static double windX() {
        return windX;
    }

    public static double windZ() {
        return windZ;
    }

    /** 1 at noon, 0 at night: the curve vanilla uses for sky light. */
    public static float daylight(ClientLevel level, float partialTick) {
        return Mth.clamp(Mth.cos(level.getTimeOfDay(partialTick) * ((float) Math.PI * 2f)) * 2f + 0.5f, 0f, 1f);
    }

    static float windLoudness() {
        return intensity * (0.35f + 0.65f * exposure) * (float) (0.55 + 0.45 * gust) * ClientConfig.WIND_VOLUME.get().floatValue();
    }

    /** Higher in gusts, lower and duller indoors. */
    static float windPitch() {
        return (float) (0.82 + 0.22 * gust - 0.12 * (1 - exposure));
    }

    /** Frost overlay tint: white in daylight, dim blue at night, warm by a fire, violet during a Frost Night. */
    static void frostTint(LocalPlayer player, float partialTick, float[] out) {
        ClientLevel level = (ClientLevel) player.level();
        BlockPos eye = BlockPos.containing(player.getEyePosition(partialTick));
        float day = daylight(level, partialTick);
        float lit = day * level.getBrightness(LightLayer.SKY, eye) / 15f;
        float block = level.getBrightness(LightLayer.BLOCK, eye) / 15f;
        float r = Mth.lerp(lit, 0.58f, 1f);
        float g = Mth.lerp(lit, 0.64f, 1f);
        float b = Mth.lerp(lit, 0.80f, 1f);
        float warm = block * (1f - lit);
        float s = siege(partialTick) * (1f - day);
        out[0] = Mth.lerp(warm, r, 1f) * Mth.lerp(s, 1f, 0.84f);
        out[1] = Mth.lerp(warm, g, 0.86f) * Mth.lerp(s, 1f, 0.78f);
        out[2] = Mth.lerp(warm, b, 0.72f);
    }

    private static boolean blinded(Camera camera) {
        return camera.getEntity() instanceof LivingEntity living
                && (living.hasEffect(MobEffects.BLINDNESS) || living.hasEffect(MobEffects.DARKNESS));
    }

    /** Fog closes in with the gusts: day 40 -> 14 blocks, night 26 -> 11. A Frost Night alone pulls it to 64. */
    public static void onRenderFog(ViewportEvent.RenderFog event) {
        Minecraft mc = Minecraft.getInstance();
        if (event.getType() != FogType.NONE || mc.level == null || blinded(event.getCamera())) return;
        float pt = (float) event.getPartialTick();
        float storm = storm(pt);
        float night = 1f - daylight(mc.level, pt);
        float siegeFog = siege(pt) * night;
        if (storm <= 0f && siegeFog <= 0f) return;
        boolean sky = event.getMode() == FogRenderer.FogMode.FOG_SKY;
        float far = event.getFarPlaneDistance();
        float near = event.getNearPlaneDistance();
        if (siegeFog > 0f && !sky) {
            far = Mth.lerp(siegeFog, far, Math.min(far, 64f));
            near = Mth.lerp(siegeFog, near, Math.min(near, 8f));
        }
        if (storm > 0f) {
            double g = Math.pow(gust, 1.3);
            float stormFar = (float) Mth.lerp(1f - night, 26 - 15 * g, 40 - 26 * g) / ClientConfig.FOG_DENSITY.get().floatValue();
            if (sky) stormFar *= 0.5f; // the sky disappears completely: no sun, no moon, only haze
            far = Mth.lerp(storm, far, Math.min(far, stormFar));
            near = Mth.lerp(storm, near, 0f);
        }
        event.setFarPlaneDistance(far);
        event.setNearPlaneDistance(near);
        event.setFogShape(FogShape.SPHERE);
        event.setCanceled(true);
    }

    /** Whitish-blue haze by day, deep navy at night, violet during a Frost Night. */
    public static void onFogColor(ViewportEvent.ComputeFogColor event) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || event.getCamera().getFluidInCamera() != FogType.NONE || blinded(event.getCamera())) return;
        float pt = (float) event.getPartialTick();
        float day = daylight(mc.level, pt);
        float s = siege(pt);
        float amount = Math.max(storm(pt), s * (1f - day) * 0.85f);
        if (amount <= 0f) return;
        event.setRed(Mth.lerp(amount, event.getRed(), Mth.lerp(day, Mth.lerp(s, NIGHT_FOG[0], SIEGE_FOG[0]), DAY_FOG[0])));
        event.setGreen(Mth.lerp(amount, event.getGreen(), Mth.lerp(day, Mth.lerp(s, NIGHT_FOG[1], SIEGE_FOG[1]), DAY_FOG[1])));
        event.setBlue(Mth.lerp(amount, event.getBlue(), Mth.lerp(day, Mth.lerp(s, NIGHT_FOG[2], SIEGE_FOG[2]), DAY_FOG[2])));
    }
}
