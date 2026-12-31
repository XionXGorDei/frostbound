package dev.frostbound.escalation.underfrost.beast;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animation.AnimatableManager;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Сердце Зимы, phase 2 (prototype): the abomination of frozen flesh and old ice the heart raises around itself. It rises
 * out of the ground and roars (still and unhurt meanwhile), walks on its knuckles, slams with both fists so that
 * everything around the target is thrown back, and when it dies it falls forward and collapses, the heart in its chest
 * going out last.
 */
public class HeartGolem extends Monster implements GeoEntity {
    /** Length of the rise animation ("spawn"). */
    static final int RISE_TICKS = 50;
    /** Length of the death animation. */
    static final int DEATH_TICKS = 60;
    private static final EntityDataAccessor<Integer> RISE = SynchedEntityData.defineId(HeartGolem.class, EntityDataSerializers.INT);
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.heart_golem.idle");
    private static final RawAnimation MOVE = RawAnimation.begin().thenLoop("animation.heart_golem.move");
    private static final RawAnimation SPAWN = RawAnimation.begin().thenPlay("animation.heart_golem.spawn");
    private static final RawAnimation DEATH = RawAnimation.begin().thenPlayAndHold("animation.heart_golem.death");
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    private final ServerBossEvent bossBar = new ServerBossEvent(getDisplayName(), BossEvent.BossBarColor.BLUE, BossEvent.BossBarOverlay.NOTCHED_10);

    public HeartGolem(EntityType<? extends Monster> type, Level level) {
        super(type, level);
        this.xpReward = 200;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 400.0).add(Attributes.ARMOR, 14.0)
                .add(Attributes.MOVEMENT_SPEED, 0.23).add(Attributes.ATTACK_DAMAGE, 16.0).add(Attributes.FOLLOW_RANGE, 40.0)
                .add(Attributes.KNOCKBACK_RESISTANCE, 0.8).add(Attributes.STEP_HEIGHT, 1.5);
    }

    @Override
    protected void defineSynchedData(SynchedEntityData.Builder builder) {
        super.defineSynchedData(builder);
        builder.define(RISE, 0);
    }

    /** Called by the heart right before the body is added to the world: play the rise first. */
    public void startRising() {
        entityData.set(RISE, RISE_TICKS);
    }

    public boolean isRising() {
        return entityData.get(RISE) > 0;
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.0, true));
        goalSelector.addGoal(7, new LookAtPlayerGoal(this, Player.class, 16.0f));
        goalSelector.addGoal(8, new RandomLookAroundGoal(this));
        targetSelector.addGoal(1, new HurtByTargetGoal(this));
        targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, false));
    }

    /** No thinking and no moving while it rises or dies. */
    @Override
    protected boolean isImmobile() {
        return super.isImmobile() || isRising();
    }

    @Override
    public void aiStep() {
        super.aiStep();
        int rise = entityData.get(RISE);
        if (rise > 0 && level() instanceof ServerLevel server) {
            int t = RISE_TICKS - rise;
            if (t == 0) server.playSound(null, blockPosition(), BeastSounds.get("heart_golem.rise"), SoundSource.HOSTILE, 3.0f, 1.0f);
            if (t == 33) server.playSound(null, blockPosition(), BeastSounds.get("heart_golem.roar"), SoundSource.HOSTILE, 4.0f, 1.0f);
            if (t < 30 && t % 3 == 0) {
                server.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.PACKED_ICE.defaultBlockState()), getX(), getY() + 0.2,
                        getZ(), 30, 1.4, 0.2, 1.4, 0.15);
            }
            entityData.set(RISE, rise - 1);
        }
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (isRising() && !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) return false;
        return super.hurt(source, amount);
    }

    @Override
    public boolean doHurtTarget(Entity target) {
        triggerAnim(BeastAnims.ACTION, "attack");
        boolean hit = super.doHurtTarget(target);
        if (level() instanceof ServerLevel server) {
            server.playSound(null, target.blockPosition(), BeastSounds.get("heart_golem.slam"), SoundSource.HOSTILE, 1.6f, 1.0f);
            server.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.PACKED_ICE.defaultBlockState()), target.getX(), target.getY(),
                    target.getZ(), 60, 1.2, 0.2, 1.2, 0.2);
            AABB area = target.getBoundingBox().inflate(3.0, 1.0, 3.0);
            for (LivingEntity near : server.getEntitiesOfClass(LivingEntity.class, area, e -> e != this && e.isAlive())) {
                double dx = near.getX() - getX();
                double dz = near.getZ() - getZ();
                double len = Math.max(0.1, Math.sqrt(dx * dx + dz * dz));
                near.push(dx / len * 1.2, 0.5, dz / len * 1.2);
                near.hurtMarked = true;
            }
        }
        return hit;
    }

    /** Falls and collapses for three seconds; the ice crumbles as it hits the ground. */
    @Override
    protected void tickDeath() {
        ++deathTime;
        if (!(level() instanceof ServerLevel server) || isRemoved()) return;
        if (deathTime == 26) {
            server.playSound(null, blockPosition(), BeastSounds.get("heart_golem.collapse"), SoundSource.HOSTILE, 3.0f, 1.0f);
        }
        if (deathTime >= 26 && deathTime % 3 == 0) {
            server.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.PACKED_ICE.defaultBlockState()), getX(), getY() + 1.0,
                    getZ(), 25, 1.5, 0.8, 1.5, 0.1);
        }
        if (deathTime >= DEATH_TICKS) {
            server.sendParticles(ParticleTypes.SNOWFLAKE, getX(), getY() + 1.5, getZ(), 150, 1.8, 1.2, 1.8, 0.1);
            level().broadcastEntityEvent(this, (byte) 60);
            remove(RemovalReason.KILLED);
        }
    }

    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        bossBar.setProgress(getHealth() / getMaxHealth());
    }

    @Override
    public void startSeenByPlayer(ServerPlayer player) {
        super.startSeenByPlayer(player);
        bossBar.addPlayer(player);
    }

    @Override
    public void stopSeenByPlayer(ServerPlayer player) {
        super.stopSeenByPlayer(player);
        bossBar.removePlayer(player);
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return isRising() ? null : BeastSounds.get("heart_golem.ambient");
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return BeastSounds.get("heart_golem.hurt");
    }

    @Override
    protected SoundEvent getDeathSound() {
        return BeastSounds.get("heart_golem.death");
    }

    @Override
    protected void playStepSound(BlockPos pos, BlockState state) {
        playSound(BeastSounds.get("heart_golem.step"), 1.2f, 1.0f);
    }

    @Override
    protected float getSoundVolume() {
        return 2.5f;
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("Rise", entityData.get(RISE));
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        entityData.set(RISE, tag.getInt("Rise"));
    }

    @Override
    public boolean canFreeze() {
        return false;
    }

    @Override
    public boolean causeFallDamage(float distance, float multiplier, DamageSource source) {
        return false;
    }

    @Override
    public boolean removeWhenFarAway(double distance) {
        return false;
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        BeastAnims.custom(this, state -> {
            // the rise starts underground at once: no blend from the standing pose into it
            state.getController().transitionLength(isRising() ? 0 : 5);
            return state.setAndContinue(isDeadOrDying() ? DEATH : isRising() ? SPAWN : state.isMoving() ? MOVE : IDLE);
        }, controllers, "heart_golem", "attack");
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return cache;
    }
}
