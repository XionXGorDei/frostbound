package dev.frostbound.escalation.underfrost.beast;

import java.util.EnumSet;

import dev.frostbound.escalation.underfrost.entity.IceCharge;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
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
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Сердце Зимы, phase 1 (prototype): the crystal heart in its shell. Hovers around its foe at a distance and fires fans
 * of ice charges; when its shell breaks (death) it raises the body of ice, phase 2 (HeartGolem).
 */
public class WinterHeart extends Monster implements GeoEntity {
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
            HeartGolem golem = Beasts.HEART_GOLEM.get().create(server);
            if (golem != null) {
                golem.moveTo(getX(), getY() - 1.0, getZ(), getYRot(), 0.0f);
                golem.finalizeSpawn(server, server.getCurrentDifficultyAt(blockPosition()), MobSpawnType.TRIGGERED, null);
                server.addFreshEntity(golem);
            }
            server.playSound(null, blockPosition(), SoundEvents.GLASS_BREAK, SoundSource.HOSTILE, 3.0f, 0.4f);
            server.sendParticles(ParticleTypes.SNOWFLAKE, getX(), getY() + 1, getZ(), 200, 1.5, 1.5, 1.5, 0.15);
        }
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
        BeastAnims.standard(this, "winter_heart", controllers);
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
            heart.level().playSound(null, heart.blockPosition(), SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.HOSTILE, 2.0f, 0.5f);
        }
    }
}
