package dev.frostbound.escalation.underfrost.beast;

import net.minecraft.util.RandomSource;
import net.minecraft.world.DifficultyInstance;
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
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        BeastAnims.custom(this, state -> state.setAndContinue(isCharging() ? DIVE : IDLE), controllers, "frost_spirit", "attack");
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return cache;
    }
}
