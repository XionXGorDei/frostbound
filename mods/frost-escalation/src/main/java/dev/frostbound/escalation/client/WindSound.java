package dev.frostbound.escalation.client;

import dev.frostbound.escalation.sound.ModSounds;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.client.sounds.SoundManager;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.phys.Vec3;

/** The blizzard howl: a loop that follows the gusts and goes dull indoors, plus a whoosh from upwind on strong gusts. */
final class WindSound extends AbstractTickableSoundInstance {
    private static WindSound current;
    private static boolean gustArmed = true;
    private static int gustCooldown;

    private WindSound() {
        super(ModSounds.BLIZZARD_WIND.get(), SoundSource.WEATHER, SoundInstance.createUnseededRandom());
        looping = true;
        delay = 0;
        volume = 0.01f;
        relative = true;
        attenuation = Attenuation.NONE;
    }

    @Override
    public void tick() {
        float target = BlizzardFx.windLoudness();
        volume += (target - volume) * 0.05f;
        pitch = BlizzardFx.windPitch();
        if (target <= 0.001f && volume < 0.005f) stop();
    }

    @Override
    public boolean canStartSilent() {
        return true;
    }

    static void tick(Minecraft mc) {
        SoundManager sounds = mc.getSoundManager();
        float loudness = mc.level == null ? 0f : BlizzardFx.windLoudness();
        if (loudness > 0.001f && (current == null || current.isStopped() || !sounds.isActive(current))) {
            current = new WindSound();
            sounds.play(current);
        }
        if (gustCooldown > 0) gustCooldown--;
        double gust = BlizzardFx.gust();
        if (gust < 0.6) gustArmed = true;
        if (mc.level == null || !gustArmed || gustCooldown > 0 || gust < 0.78 || loudness < 0.05f) return;
        gustArmed = false;
        gustCooldown = 60;
        Vec3 cam = mc.gameRenderer.getMainCamera().getPosition();
        double len = Math.max(1e-4, Math.hypot(BlizzardFx.windX(), BlizzardFx.windZ()));
        double x = cam.x - BlizzardFx.windX() / len * 6;
        double z = cam.z - BlizzardFx.windZ() / len * 6;
        RandomSource random = mc.level.random;
        sounds.play(new SimpleSoundInstance(ModSounds.BLIZZARD_GUST.get(), SoundSource.WEATHER,
                Math.min(1f, loudness * 1.4f), 0.85f + random.nextFloat() * 0.3f, random, x, cam.y + 1.5, z));
    }
}
