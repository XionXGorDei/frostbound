package dev.frostbound.escalation.client;

import dev.frostbound.escalation.particle.ModParticles;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.ParticleEngine;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.tags.EntityTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.animal.AbstractGolem;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.SnowLayerBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.Vec3;

/** Spawns blizzard particles around the camera and breath vapour from creatures in the cold. */
final class BlizzardEmitter {
    private static final RandomSource RANDOM = RandomSource.create();

    private BlizzardEmitter() {}

    /** Snow is spawned upwind of the camera, so the cloud of flakes streams past it. */
    static void tick(Minecraft mc, ClientLevel level, Vec3 cam, float intensity) {
        float density = intensity * vanillaFactor(mc) * ClientConfig.PARTICLES.get().floatValue();
        if (density <= 0f) return;
        ParticleEngine engine = mc.particleEngine;
        double wx = BlizzardFx.windX();
        double wz = BlizzardFx.windZ();
        float gusts = (float) (0.6 + 0.8 * BlizzardFx.gust());
        spawn(engine, level, cam, ModParticles.SNOW.get(), 30 * density * gusts, 2.0, 16, -5, 10, wx * -14, wz * -14);
        spawn(engine, level, cam, ModParticles.FLAKE.get(), 6 * density * gusts, 1.6, 9, -3, 5, wx * -6, wz * -6);
        spawn(engine, level, cam, ModParticles.STREAK.get(), 9 * density * gusts, 1.6, 8, -2, 4, wx * -5, wz * -5);
        spawn(engine, level, cam, ModParticles.CRYSTAL.get(), 1.5 * density, 1.6, 9, -2, 4, wx * -8, wz * -8);
        drift(engine, level, cam, 3 * density * (0.4 + 1.6 * BlizzardFx.gust()), wx, wz);
    }

    private static void spawn(ParticleEngine engine, ClientLevel level, Vec3 cam, ParticleOptions type, double rate,
                              double minDist, double radius, double below, double above, double offX, double offZ) {
        for (int i = count(rate); i > 0; i--) {
            double angle = RANDOM.nextDouble() * Math.PI * 2;
            double r = radius * Math.pow(RANDOM.nextDouble(), 0.75); // denser close to the camera
            double x = cam.x + offX + Math.cos(angle) * r;
            double z = cam.z + offZ + Math.sin(angle) * r;
            double y = cam.y + below + RANDOM.nextDouble() * (above - below);
            if (cam.distanceToSqr(x, y, z) < minDist * minDist) continue;
            if (y < level.getHeight(Heightmap.Types.MOTION_BLOCKING, Mth.floor(x), Mth.floor(z))) continue;
            engine.createParticle(type, x, y, z, BlizzardFx.windX(), -0.08, BlizzardFx.windZ());
        }
    }

    /** Ground drift hugs the snow surface and races along with the wind, more of it in gusts. */
    private static void drift(ParticleEngine engine, ClientLevel level, Vec3 cam, double rate, double wx, double wz) {
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos();
        for (int i = count(rate); i > 0; i--) {
            double angle = RANDOM.nextDouble() * Math.PI * 2;
            double r = 3 + RANDOM.nextDouble() * 11;
            double x = cam.x - wx * 8 + Math.cos(angle) * r;
            double z = cam.z - wz * 8 + Math.sin(angle) * r;
            int surface = level.getHeight(Heightmap.Types.MOTION_BLOCKING, Mth.floor(x), Mth.floor(z));
            if (Math.abs(surface - cam.y) > 10) continue;
            double ground = surface;
            BlockState top = level.getBlockState(pos.set(Mth.floor(x), surface - 1, Mth.floor(z)));
            if (top.getBlock() instanceof SnowLayerBlock) ground = surface - 1 + top.getValue(SnowLayerBlock.LAYERS) / 8.0;
            double y = ground + 0.08 + RANDOM.nextDouble() * 0.45;
            engine.createParticle(ModParticles.DRIFT.get(), x, y, z, wx * 1.4, 0, wz * 1.4);
        }
    }

    /** A puff every 2.5 s from every breathing creature within 24 blocks, when it is cold enough to snow. */
    static void tickBreath(Minecraft mc, ClientLevel level, Vec3 cam) {
        if (!ClientConfig.BREATH.get() || vanillaFactor(mc) < 0.3f) return;
        long time = level.getGameTime();
        for (Entity entity : level.entitiesForRendering()) {
            if (!(entity instanceof LivingEntity living) || (time + entity.getId() * 13L) % 50 != 0) continue;
            if (!breathes(living) || living.distanceToSqr(cam) > 24 * 24) continue;
            if (living == mc.player && mc.options.getCameraType().isFirstPerson()) continue;
            if (living.isInvisible() || living.isUnderWater() || living.isDeadOrDying()) continue;
            BlockPos head = BlockPos.containing(living.getEyePosition());
            if (!ClientState.stormy() && !level.getBiome(head).value().coldEnoughToSnow(head)) continue;
            Vec3 look = living.getViewVector(1f);
            double reach = living.getBbWidth() * 0.5 + 0.1;
            Vec3 mouth = living.getEyePosition().add(look.x * reach, look.y * reach - 0.1 * living.getScale(), look.z * reach);
            for (int i = 0; i < 3; i++) {
                mc.particleEngine.createParticle(ModParticles.BREATH.get(), mouth.x, mouth.y, mouth.z,
                        look.x * 0.04 + (RANDOM.nextDouble() - 0.5) * 0.012, 0.004 + look.y * 0.02,
                        look.z * 0.04 + (RANDOM.nextDouble() - 0.5) * 0.012);
            }
        }
    }

    /** Players and living mobs breathe; undead and golems do not. */
    private static boolean breathes(LivingEntity entity) {
        if (entity instanceof Player player) return !player.isSpectator();
        return entity instanceof Mob && !entity.getType().is(EntityTypeTags.UNDEAD) && !(entity instanceof AbstractGolem);
    }

    private static float vanillaFactor(Minecraft mc) {
        return switch (mc.options.particles().get()) {
            case ALL -> 1f;
            case DECREASED -> 0.5f;
            case MINIMAL -> 0.2f;
        };
    }

    private static int count(double rate) {
        int n = (int) rate;
        return RANDOM.nextDouble() < rate - n ? n + 1 : n;
    }
}
