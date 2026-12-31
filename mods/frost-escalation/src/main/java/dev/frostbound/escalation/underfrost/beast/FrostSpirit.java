package dev.frostbound.escalation.underfrost.beast;

import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.RandomSource;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Vex;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animation.AnimatableManager;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

/** Морозный дух: a hooded soul light of the frozen soul valley. Flies through walls like a vex; its claws freeze. */
public class FrostSpirit extends Vex implements GeoEntity {
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.frost_spirit.idle");
    private static final RawAnimation DEATH = BeastAnims.death("frost_spirit");
    private static final RawAnimation DIVE = RawAnimation.begin().thenLoop("animation.frost_spirit.move");
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);

    public FrostSpirit(EntityType<? extends Vex> type, Level level) {
        super(type, level);
    }

    @Override
    protected void populateDefaultEquipmentSlots(RandomSource random, DifficultyInstance difficulty) {}

    @Override
    public boolean doHurtTarget(Entity target) {
        triggerAnim(BeastAnims.ACTION, "attack");
        boolean hit = super.doHurtTarget(target);
        if (hit && target instanceof LivingEntity living && living.canFreeze()) {
            living.setTicksFrozen(Math.min(living.getTicksRequiredToFreeze() + 60, living.getTicksFrozen() + 60));
        }
        return hit;
    }

    @Override
    public boolean canFreeze() {
        return false;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return BeastSounds.get("frost_spirit.ambient");
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return BeastSounds.get("frost_spirit.hurt");
    }

    @Override
    protected SoundEvent getDeathSound() {
        return BeastSounds.get("frost_spirit.death");
    }

    /** The vex's charge goal plays its own shriek: ours instead. */
    @Override
    public void playSound(SoundEvent sound, float volume, float pitch) {
        super.playSound(sound == SoundEvents.VEX_CHARGE ? BeastSounds.get("frost_spirit.charge") : sound, volume, pitch);
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        BeastAnims.custom(this, state -> state.setAndContinue(isDeadOrDying() ? DEATH : isCharging() ? DIVE : IDLE), controllers, "frost_spirit", "attack");
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return cache;
    }
}
