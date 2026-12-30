package dev.frostbound.escalation.underfrost.beast;

import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Slime;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animation.AnimatableManager;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

/** Азотный слизень: a slime of liquid nitrogen around a crystal heart. Splits like a slime; its touch freezes. */
public class NitrogenSlime extends Slime implements GeoEntity {
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.nitrogen_slime.idle");
    private static final RawAnimation HOP = RawAnimation.begin().thenLoop("animation.nitrogen_slime.move");
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);

    public NitrogenSlime(EntityType<? extends Slime> type, Level level) {
        super(type, level);
    }

    @Override
    protected ParticleOptions getParticleType() {
        return ParticleTypes.SNOWFLAKE;
    }

    @Override
    public boolean canFreeze() {
        return false;
    }

    @Override
    protected void dealDamage(LivingEntity target) {
        if (isAlive() && isWithinMeleeAttackRange(target) && hasLineOfSight(target)) {
            triggerAnim(BeastAnims.ACTION, "attack");
            if (target.canFreeze()) target.setTicksFrozen(Math.min(target.getTicksRequiredToFreeze() + 40, target.getTicksFrozen() + 30));
        }
        super.dealDamage(target);
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        BeastAnims.custom(this, state -> state.setAndContinue(onGround() ? IDLE : HOP), controllers, "nitrogen_slime", "attack");
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return cache;
    }
}
