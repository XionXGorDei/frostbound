package dev.frostbound.escalation.underfrost.beast;

import java.util.EnumSet;

import dev.frostbound.escalation.underfrost.entity.IceCharge;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.control.FlyingMoveControl;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.ai.navigation.FlyingPathNavigation;
import net.minecraft.world.entity.ai.navigation.PathNavigation;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.animation.AnimatableManager;
import software.bernie.geckolib.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Сердце Зимы, phase 1 (prototype): the frozen heart in its shell. Hovers around its foe at a distance and fires fans
 * of ice charges. When it dies its shell breaks (a two-second death animation), and where it fell the body of ice
 * rises: phase 2 (HeartGolem).
 */
public class WinterHeart extends Monster implements GeoEntity {
    /** Length of the death animation; the body rises when it ends. */
    static final int DEATH_TICKS = 40;
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.winter_heart.idle");
    private static final RawAnimation MOVE = RawAnimation.begin().thenLoop("animation.winter_heart.move");
    private static final RawAnimation DEATH = RawAnimation.begin().thenPlayAndHold("animation.winter_heart.death");
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    private final ServerBossEvent bossBar = new ServerBossEvent(getDisplayName(), BossEvent.BossBarColor.BLUE, BossEvent.BossBarOverlay.NOTCHED_10);

    public WinterHeart(EntityType<? extends Monster> type, Level level) {
        super(type, level);
        setNoGravity(true);
        this.moveControl = new FlyingMoveControl(this, 10, true);
        this.xpReward = 100;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 300.0).add(Attributes.ARMOR, 12.0)
                .add(Attributes.FLYING_SPEED, 0.35).add(Attributes.MOVEMENT_SPEED, 0.25).add(Attributes.FOLLOW_RANGE, 40.0)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1.0);
    }

    @Override
    protected PathNavigation createNavigation(Level level) {
        FlyingPathNavigation nav = new FlyingPathNavigation(this, level);
        nav.setCanOpenDoors(false);
        nav.setCanFloat(true);
        return nav;
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(2, new VolleyGoal(this));
        targetSelector.addGoal(1, new HurtByTargetGoal(this));
        targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, false));
    }

    @Override
    public void die(DamageSource source) {
        super.die(source);
        if (level() instanceof ServerLevel server) {
            server.playSound(null, blockPosition(), BeastSounds.get("winter_heart.death"), SoundSource.HOSTILE, 3.0f, 1.0f);
            server.sendParticles(ParticleTypes.SNOWFLAKE, getX(), getY() + 1, getZ(), 120, 1.2, 1.2, 1.2, 0.2);
        }
    }

    /** The shell breaks for two seconds; then the body of ice rises on the ground under the heart. */
    @Override
    protected void tickDeath() {
        ++deathTime;
        if (!(level() instanceof ServerLevel server) || isRemoved()) return;
        if (deathTime % 4 == 0) {
            server.sendParticles(ParticleTypes.SNOWFLAKE, getX(), getY(0.5), getZ(), 12, 0.8, 0.8, 0.8, 0.08);
        }
        if (deathTime >= DEATH_TICKS) {
            HeartGolem golem = Beasts.HEART_GOLEM.get().create(server);
            if (golem != null) {
                BlockPos ground = groundBelow(blockPosition());
                golem.moveTo(getX(), ground.getY(), getZ(), getYRot(), 0.0f);
                golem.finalizeSpawn(server, server.getCurrentDifficultyAt(ground), MobSpawnType.TRIGGERED, null);
                golem.startRising();
                server.addFreshEntity(golem);
            }
            server.sendParticles(ParticleTypes.SNOWFLAKE, getX(), getY() + 1, getZ(), 200, 1.5, 1.5, 1.5, 0.15);
            level().broadcastEntityEvent(this, (byte) 60);
            remove(RemovalReason.KILLED);
        }
    }

    /** First standing place at or below pos (up to 32 blocks down), else pos itself. */
    private BlockPos groundBelow(BlockPos pos) {
        BlockPos.MutableBlockPos p = pos.mutable();
        for (int i = 0; i < 32 && p.getY() > level().getMinBuildHeight(); i++) {
            BlockPos below = p.below();
            if (!level().getBlockState(below).getCollisionShape(level(), below).isEmpty()) return p.immutable();
            p.move(Direction.DOWN);
        }
        return pos;
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide && random.nextInt(2) == 0) {
            level().addParticle(ParticleTypes.SNOWFLAKE, getRandomX(1.2), getRandomY(), getRandomZ(1.2), 0, -0.02, 0);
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

    /** Its beat: every two seconds or so. */
    @Override
    protected SoundEvent getAmbientSound() {
        return BeastSounds.get("winter_heart.ambient");
    }

    @Override
    public int getAmbientSoundInterval() {
        return 40;
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return BeastSounds.get("winter_heart.hurt");
    }

    /** The shattering plays in die(), loud and from the start of the death. */
    @Override
    protected SoundEvent getDeathSound() {
        return null;
    }

    @Override
    protected float getSoundVolume() {
        return 2.0f;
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
        BeastAnims.custom(this, state -> state.setAndContinue(isDeadOrDying() ? DEATH : state.isMoving() ? MOVE : IDLE), controllers,
                "winter_heart", "attack");
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return cache;
    }

    /** Keep 7-11 blocks away from the target at a little above its head; every 4 seconds, a fan of five ice charges. */
    static class VolleyGoal extends Goal {
        private final WinterHeart heart;
        private int cooldown = 40;

        VolleyGoal(WinterHeart heart) {
            this.heart = heart;
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            LivingEntity t = heart.getTarget();
            return t != null && t.isAlive() && heart.canAttack(t);
        }

        @Override
        public boolean requiresUpdateEveryTick() {
            return true;
        }

        @Override
        public void tick() {
            LivingEntity t = heart.getTarget();
            if (t == null) return;
            heart.getLookControl().setLookAt(t, 30.0f, 30.0f);
            double dist = heart.distanceTo(t);
            if (dist > 11 || dist < 7 || heart.tickCount % 60 == 0) {
                double a = heart.random.nextDouble() * Math.PI * 2;
                heart.getMoveControl().setWantedPosition(t.getX() + Math.cos(a) * 9, t.getY() + 3 + heart.random.nextDouble() * 2,
                        t.getZ() + Math.sin(a) * 9, 1.0);
            }
            if (--cooldown > 0) return;
            cooldown = 80;
            heart.triggerAnim(BeastAnims.ACTION, "attack");
            Vec3 base = new Vec3(t.getX() - heart.getX(), t.getY(0.5) - heart.getY(0.5), t.getZ() - heart.getZ()).normalize();
            for (int i = -2; i <= 2; i++) {
                Vec3 dir = base.yRot((float) Math.toRadians(i * 9));
                IceCharge charge = new IceCharge(heart.level(), heart, dir);
                charge.setPos(heart.getX() + dir.x, heart.getY(0.5), heart.getZ() + dir.z);
                heart.level().addFreshEntity(charge);
            }
            heart.level().playSound(null, heart.blockPosition(), BeastSounds.get("winter_heart.shoot"), SoundSource.HOSTILE, 2.0f, 1.0f);
        }
    }
}
