package dev.frostbound.escalation.underfrost.entity;

import java.util.EnumSet;

import dev.frostbound.escalation.underfrost.Underfrost;
import net.minecraft.core.BlockPos;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.control.MoveControl;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Ghast;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.phys.Vec3;

/**
 * Призрак Стужи: a pale, half-transparent ghast at half size that drifts over the nitrogen sea and spits ice charges.
 * Uses the ghast's flight and charging state; the goals are our own (vanilla's are package-private).
 */
public class FrostWraith extends Ghast {
    public FrostWraith(EntityType<? extends FrostWraith> type, Level level) {
        super(type, level);
        this.xpReward = 8;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Ghast.createAttributes().add(Attributes.MAX_HEALTH, 16.0).add(Attributes.FOLLOW_RANGE, 64.0);
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(5, new FloatAroundGoal(this));
        goalSelector.addGoal(7, new LookGoal(this));
        goalSelector.addGoal(7, new ShootIceGoal(this));
        targetSelector.addGoal(1, new NearestAttackableTargetGoal<>(this, Player.class, 10, true, false,
                p -> Math.abs(p.getY() - getY()) <= 8.0));
    }

    @Override
    protected float getSoundVolume() {
        return 2.0f;
    }

    @Override
    public float getVoicePitch() {
        return super.getVoicePitch() * 1.4f;
    }

    @Override
    public boolean canFreeze() {
        return false;
    }

    public static boolean checkWraithSpawnRules(EntityType<FrostWraith> type, LevelAccessor level, MobSpawnType reason, BlockPos pos, RandomSource random) {
        return level.getDifficulty() != Difficulty.PEACEFUL && random.nextInt(12) == 0 && checkMobSpawnRules(type, level, reason, pos, random);
    }

    private static final class LookGoal extends Goal {
        private final FrostWraith wraith;

        LookGoal(FrostWraith wraith) {
            this.wraith = wraith;
            setFlags(EnumSet.of(Goal.Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            return true;
        }

        @Override
        public boolean requiresUpdateEveryTick() {
            return true;
        }

        @Override
        public void tick() {
            LivingEntity target = wraith.getTarget();
            if (target == null) {
                Vec3 motion = wraith.getDeltaMovement();
                wraith.setYRot(-((float) Mth.atan2(motion.x, motion.z)) * Mth.RAD_TO_DEG);
            } else if (target.distanceToSqr(wraith) < 4096.0) {
                wraith.setYRot(-((float) Mth.atan2(target.getX() - wraith.getX(), target.getZ() - wraith.getZ())) * Mth.RAD_TO_DEG);
            }
            wraith.yBodyRot = wraith.getYRot();
        }
    }

    private static final class ShootIceGoal extends Goal {
        private final FrostWraith wraith;
        private int chargeTime;

        ShootIceGoal(FrostWraith wraith) {
            this.wraith = wraith;
        }

        @Override
        public boolean canUse() {
            return wraith.getTarget() != null;
        }

        @Override
        public void start() {
            chargeTime = 0;
        }

        @Override
        public void stop() {
            wraith.setCharging(false);
        }

        @Override
        public boolean requiresUpdateEveryTick() {
            return true;
        }

        @Override
        public void tick() {
            LivingEntity target = wraith.getTarget();
            if (target == null) return;
            if (target.distanceToSqr(wraith) < 4096.0 && wraith.hasLineOfSight(target)) {
                Level level = wraith.level();
                chargeTime++;
                if (chargeTime == 10 && !wraith.isSilent()) {
                    level.playSound(null, wraith.blockPosition(), SoundEvents.GHAST_WARN, SoundSource.HOSTILE, 2.0f, 1.5f);
                }
                if (chargeTime == 20) {
                    Vec3 view = wraith.getViewVector(1.0f);
                    Vec3 direction = new Vec3(target.getX() - (wraith.getX() + view.x * 2.0), target.getY(0.5) - (0.5 + wraith.getY(0.5)),
                            target.getZ() - (wraith.getZ() + view.z * 2.0));
                    if (!wraith.isSilent()) {
                        level.playSound(null, wraith.blockPosition(), SoundEvents.GHAST_SHOOT, SoundSource.HOSTILE, 2.0f, 1.5f);
                    }
                    IceCharge charge = new IceCharge(level, wraith, direction.normalize());
                    charge.setPos(wraith.getX() + view.x * 2.0, wraith.getY(0.5) + 0.3, wraith.getZ() + view.z * 2.0);
                    level.addFreshEntity(charge);
                    chargeTime = -30;
                }
            } else if (chargeTime > 0) {
                chargeTime--;
            }
            wraith.setCharging(chargeTime > 10);
        }
    }

    /** Wanders within 16 blocks; in the Underfrost it keeps between 6 and 40 blocks above the nitrogen sea. */
    private static final class FloatAroundGoal extends Goal {
        private final FrostWraith wraith;

        FloatAroundGoal(FrostWraith wraith) {
            this.wraith = wraith;
            setFlags(EnumSet.of(Goal.Flag.MOVE));
        }

        @Override
        public boolean canUse() {
            MoveControl control = wraith.getMoveControl();
            if (!control.hasWanted()) return true;
            double dx = control.getWantedX() - wraith.getX();
            double dy = control.getWantedY() - wraith.getY();
            double dz = control.getWantedZ() - wraith.getZ();
            double d = dx * dx + dy * dy + dz * dz;
            return d < 1.0 || d > 3600.0;
        }

        @Override
        public boolean canContinueToUse() {
            return false;
        }

        @Override
        public void start() {
            RandomSource random = wraith.getRandom();
            double x = wraith.getX() + (random.nextFloat() * 2f - 1f) * 16f;
            double y = wraith.getY() + (random.nextFloat() * 2f - 1f) * 10f;
            double z = wraith.getZ() + (random.nextFloat() * 2f - 1f) * 16f;
            if (Underfrost.is(wraith.level())) {
                int sea = wraith.level().getSeaLevel();
                y = Mth.clamp(y, sea + 6, sea + 40);
            }
            wraith.getMoveControl().setWantedPosition(x, y, z, 1.0);
        }
    }
}
