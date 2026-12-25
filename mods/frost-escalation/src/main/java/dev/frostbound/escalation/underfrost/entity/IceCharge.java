package dev.frostbound.escalation.underfrost.entity;

import dev.frostbound.escalation.underfrost.UnderfrostEntities;
import dev.frostbound.escalation.underfrost.UnderfrostItems;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.AbstractHurtingProjectile;
import net.minecraft.world.entity.projectile.ItemSupplier;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/** The frost wraith's shot: bursts into a freezing cloud (damage, frost, slowness). Breaks no blocks, sets no fires. */
public class IceCharge extends AbstractHurtingProjectile implements ItemSupplier {
    private static final float DAMAGE = 5.0f;
    private static final double RADIUS = 2.5;

    public IceCharge(EntityType<? extends IceCharge> type, Level level) {
        super(type, level);
    }

    public IceCharge(Level level, LivingEntity owner, Vec3 direction) {
        super(UnderfrostEntities.ICE_CHARGE.get(), owner, direction, level);
    }

    @Override
    protected void onHit(HitResult result) {
        super.onHit(result);
        if (!(level() instanceof ServerLevel server)) return;
        Entity owner = getOwner();
        DamageSource source = owner instanceof LivingEntity living ? damageSources().mobProjectile(this, living) : damageSources().freeze();
        AABB area = getBoundingBox().inflate(RADIUS);
        for (LivingEntity target : server.getEntitiesOfClass(LivingEntity.class, area, e -> e != owner && e.isAlive())) {
            if (target.distanceToSqr(this) > RADIUS * RADIUS * 1.5) continue;
            target.hurt(source, DAMAGE);
            if (target.canFreeze()) {
                target.setTicksFrozen(Math.min(target.getTicksRequiredToFreeze() + 120, target.getTicksFrozen() + 140));
            }
            target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 1), owner);
        }
        server.sendParticles(ParticleTypes.SNOWFLAKE, getX(), getY(), getZ(), 40, 0.8, 0.8, 0.8, 0.1);
        server.sendParticles(ParticleTypes.ITEM_SNOWBALL, getX(), getY(), getZ(), 20, 0.4, 0.4, 0.4, 0.1);
        server.playSound(null, getX(), getY(), getZ(), SoundEvents.GLASS_BREAK, SoundSource.HOSTILE, 1.0f, 1.3f);
        server.playSound(null, getX(), getY(), getZ(), SoundEvents.PLAYER_HURT_FREEZE, SoundSource.HOSTILE, 0.8f, 0.8f);
        discard();
    }

    @Override
    protected boolean shouldBurn() {
        return false;
    }

    @Override
    protected ParticleOptions getTrailParticle() {
        return ParticleTypes.SNOWFLAKE;
    }

    @Override
    public ItemStack getItem() {
        return new ItemStack(UnderfrostItems.ICE_CHARGE.get());
    }
}
