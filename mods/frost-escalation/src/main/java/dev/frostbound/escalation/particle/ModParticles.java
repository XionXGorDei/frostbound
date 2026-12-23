package dev.frostbound.escalation.particle;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.core.registries.Registries;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/** Blizzard particles. Spawned client-side only (see client.BlizzardEmitter); registered on both sides like any particle type. */
public final class ModParticles {
    public static final DeferredRegister<ParticleType<?>> PARTICLES = DeferredRegister.create(Registries.PARTICLE_TYPE, FrostEscalation.MODID);

    /** Small distant flakes. */
    public static final DeferredHolder<ParticleType<?>, SimpleParticleType> SNOW = register("blizzard_snow");
    /** Big flakes tumbling near the camera. */
    public static final DeferredHolder<ParticleType<?>, SimpleParticleType> FLAKE = register("blizzard_flake");
    /** Fast flakes drawn as streaks along their screen-space motion. */
    public static final DeferredHolder<ParticleType<?>, SimpleParticleType> STREAK = register("blizzard_streak");
    /** Ice grit that glints now and then. */
    public static final DeferredHolder<ParticleType<?>, SimpleParticleType> CRYSTAL = register("ice_crystal");
    /** Ground drift: snow dust racing along the surface. */
    public static final DeferredHolder<ParticleType<?>, SimpleParticleType> DRIFT = register("snow_drift");
    /** Breath vapour of players and living mobs in the cold. */
    public static final DeferredHolder<ParticleType<?>, SimpleParticleType> BREATH = register("frost_breath");

    private ModParticles() {}

    private static DeferredHolder<ParticleType<?>, SimpleParticleType> register(String name) {
        return PARTICLES.register(name, () -> new SimpleParticleType(false));
    }
}
