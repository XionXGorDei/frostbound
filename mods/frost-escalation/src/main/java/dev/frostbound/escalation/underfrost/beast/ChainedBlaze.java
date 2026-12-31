package dev.frostbound.escalation.underfrost.beast;

import java.util.EnumSet;

import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.SmallFireball;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animation.AnimatableManager;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Скованный ифрит: a fire spirit frozen into a block of ice in the ice fortress keep. While chained it only watches and
 * takes the hits through its ice; at half health the ice bursts (break_free) and it hovers in place hurling fireballs.
 */
public class ChainedBlaze extends Monster implements GeoEntity {
    private static final EntityDataAccessor<Boolean> FREED = SynchedEntityData.defineId(ChainedBlaze.class, EntityDataSerializers.BOOLEAN);
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.chained_blaze.idle");
    private static final RawAnimation DEATH = BeastAnims.death("chained_blaze");
    private static final RawAnimation RAGE = RawAnimation.begin().thenLoop("animation.chained_blaze.move");
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    private int freedTicks;

    public ChainedBlaze(EntityType<? extends Monster> type, Level level) {
        super(type, level);
        setNoGravity(true);
        this.xpReward = 40;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 80.0).add(Attributes.MOVEMENT_SPEED, 0.0)
                .add(Attributes.FOLLOW_RANGE, 24.0).add(Attributes.KNOCKBACK_RESISTANCE, 1.0).add(Attributes.ARMOR, 4.0);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(FREED, false);
    }

    public boolean isFreed() {
        return entityData.get(FREED);
    }

    /** Ticks since it broke free as seen on this side (the renderer drops the ice once the shatter has played). */
    public int freedTicks() {
        return freedTicks;
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(4, new FireballGoal(this));
        goalSelector.addGoal(8, new LookAtPlayerGoal(this, Player.class, 16.0f));
        targetSelector.addGoal(1, new HurtByTargetGoal(this));
        targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true));
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean hurt = super.hurt(source, amount);
        if (hurt && !level().isClientSide && !isFreed()) {
            level().playSound(null, blockPosition(), BeastSounds.get("chained_blaze.hurt_ice"), SoundSource.HOSTILE, 1.0f, 1.0f);
            if (getHealth() <= getMaxHealth() * 0.5f) breakFree();
        }
        return hurt;
    }

    private void breakFree() {
        entityData.set(FREED, true);
        triggerAnim(BeastAnims.ACTION, "break_free");
        if (level() instanceof ServerLevel server) {
            server.playSound(null, blockPosition(), BeastSounds.get("chained_blaze.break_free"), SoundSource.HOSTILE, 2.0f, 1.0f);
            server.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.ICE.defaultBlockState()), getX(), getY() + 0.9, getZ(),
                    120, 0.6, 0.8, 0.6, 0.2);
            server.sendParticles(ParticleTypes.FLAME, getX(), getY() + 1.0, getZ(), 40, 0.4, 0.5, 0.4, 0.05);
        }
    }

    @Override
    public void aiStep() {
        super.aiStep();
        freedTicks = isFreed() ? freedTicks + 1 : 0;
        if (level().isClientSide && isFreed() && random.nextInt(3) == 0) {
            level().addParticle(ParticleTypes.FLAME, getRandomX(0.5), getRandomY(), getRandomZ(0.5), 0, 0.02, 0);
        }
    }

    @Override
    public boolean fireImmune() {
        return true;
    }

    @Override
    public boolean isPushable() {
        return false;
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("Freed", isFreed());
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        entityData.set(FREED, tag.getBoolean("Freed"));
        if (isFreed()) freedTicks = 100;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return BeastSounds.get(isFreed() ? "chained_blaze.ambient_free" : "chained_blaze.ambient");
    }

    /** While chained the hits land on the ice (hurt() plays the cracking); the blaze itself cries out only once free. */
    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return isFreed() ? BeastSounds.get("chained_blaze.hurt") : null;
    }

    @Override
    protected SoundEvent getDeathSound() {
        return BeastSounds.get("chained_blaze.death");
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        BeastAnims.custom(this, state -> state.setAndContinue(isDeadOrDying() ? DEATH : isFreed() ? RAGE : IDLE), controllers, "chained_blaze", "attack", "break_free");
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return cache;
    }

    /** Once free: a volley of three fireballs every three seconds at whatever it is fighting. */
    static class FireballGoal extends Goal {
        private final ChainedBlaze blaze;
        private int cooldown;
        private int shots;

        FireballGoal(ChainedBlaze blaze) {
            this.blaze = blaze;
            setFlags(EnumSet.of(Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            LivingEntity target = blaze.getTarget();
            return blaze.isFreed() && target != null && target.isAlive() && blaze.canAttack(target);
        }

        @Override
        public boolean requiresUpdateEveryTick() {
            return true;
        }

        @Override
        public void tick() {
            LivingEntity target = blaze.getTarget();
            if (target == null) return;
            blaze.getLookControl().setLookAt(target, 30.0f, 30.0f);
            if (--cooldown > 0) return;
            if (shots == 0) {
                blaze.triggerAnim(BeastAnims.ACTION, "attack");
                shots = 3;
            }
            Vec3 dir = new Vec3(target.getX() - blaze.getX(), target.getY(0.5) - blaze.getY(0.6), target.getZ() - blaze.getZ());
            SmallFireball ball = new SmallFireball(blaze.level(), blaze, dir.normalize().add(blaze.random.nextGaussian() * 0.05, 0,
                    blaze.random.nextGaussian() * 0.05));
            ball.setPos(blaze.getX(), blaze.getY(0.6), blaze.getZ());
            blaze.level().addFreshEntity(ball);
            blaze.level().playSound(null, blaze.blockPosition(), BeastSounds.get("chained_blaze.shoot"), SoundSource.HOSTILE, 1.0f, 1.0f);
            shots--;
            cooldown = shots > 0 ? 6 : 60;
        }
    }
}
