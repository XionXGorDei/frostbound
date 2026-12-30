package dev.frostbound.escalation.underfrost.beast;

import dev.frostbound.escalation.underfrost.UnderfrostFluids;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.monster.Strider;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.FluidState;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animation.AnimatableManager;
import software.bernie.geckolib.util.GeckoLibUtil;

/** Азотный бродяга: walks over liquid nitrogen the way a strider walks over lava, and is never cold on it. Rideable. */
public class NitrogenStrider extends Strider implements GeoEntity {
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);

    public NitrogenStrider(EntityType<? extends Strider> type, Level level) {
        super(type, level);
    }

    @Override
    public boolean isSuffocating() {
        return false;
    }

    @Override
    public boolean canStandOnFluid(FluidState fluid) {
        return fluid.is(FluidTags.LAVA) || fluid.getFluidType() == UnderfrostFluids.NITROGEN_TYPE.get();
    }

    @Override
    public Strider getBreedOffspring(ServerLevel level, AgeableMob otherParent) {
        return Beasts.NITROGEN_STRIDER.get().create(level);
    }

    @Override
    public boolean canFreeze() {
        return false;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return BeastSounds.get("nitrogen_strider.ambient");
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return BeastSounds.get("nitrogen_strider.hurt");
    }

    @Override
    protected SoundEvent getDeathSound() {
        return BeastSounds.get("nitrogen_strider.death");
    }

    @Override
    protected void playStepSound(BlockPos pos, BlockState state) {
        playSound(BeastSounds.get("nitrogen_strider.step"), 0.6f, 1.0f);
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        BeastAnims.standard(this, "nitrogen_strider", controllers);
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return cache;
    }
}
