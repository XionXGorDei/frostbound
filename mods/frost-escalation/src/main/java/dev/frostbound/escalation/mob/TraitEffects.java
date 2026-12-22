package dev.frostbound.escalation.mob;

import java.util.EnumSet;

import dev.frostbound.escalation.Config;
import dev.frostbound.escalation.RewardCommands;
import dev.frostbound.escalation.item.ModItems;
import dev.frostbound.escalation.skill.SkillAbilities;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;
import net.neoforged.neoforge.event.entity.living.LivingExperienceDropEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;

/** Runtime behaviour of elite traits. */
public final class TraitEffects {
    private static final String SUMMONED_TAG = "frostescalation:summoned";

    private TraitEffects() {}

    @SubscribeEvent
    public static void onDamage(LivingDamageEvent.Post event) {
        LivingEntity victim = event.getEntity();
        if (victim.level().isClientSide) return;

        // Icy: hits freeze the target.
        if (event.getSource().getEntity() instanceof LivingEntity attacker && Trait.has(attacker, Trait.ICY)) {
            freeze(victim, Config.ICY_FREEZE_TICKS.get());
        }

        // Summoner: calls for help once, when dropping below half health.
        if (victim instanceof Mob mob && !mob.isDeadOrDying()
                && mob.getHealth() < mob.getMaxHealth() / 2
                && !mob.getPersistentData().getBoolean(SUMMONED_TAG)
                && Trait.has(mob, Trait.SUMMONER)
                && mob.level() instanceof ServerLevel level) {
            mob.getPersistentData().putBoolean(SUMMONED_TAG, true);
            summonHelpers(level, mob);
        }
    }

    @SubscribeEvent
    public static void onTick(EntityTickEvent.Post event) {
        // Tough: own regeneration, because undead mobs ignore the Regeneration effect.
        if (event.getEntity() instanceof Mob mob && mob.tickCount % 40 == 0 && !mob.level().isClientSide
                && mob.isAlive() && mob.getHealth() < mob.getMaxHealth() && Trait.has(mob, Trait.TOUGH)) {
            mob.heal(1.0f + mob.getMaxHealth() * 0.01f);
        }
    }

    @SubscribeEvent
    public static void onDeath(LivingDeathEvent event) {
        LivingEntity dead = event.getEntity();
        if (!(dead.level() instanceof ServerLevel level)) return;
        EnumSet<Trait> traits = Trait.of(dead);
        if (traits.isEmpty()) return;
        if (event.getSource().getEntity() instanceof ServerPlayer killer) {
            RewardCommands.run(killer, Config.ELITE_KILL_COMMANDS.get());
        }
        if (!traits.contains(Trait.EXPLOSIVE)) return;
        // Explosive: frost burst that hurts and freezes nearby players, never breaks blocks.
        level.sendParticles(ParticleTypes.SNOWFLAKE, dead.getX(), dead.getY() + 1, dead.getZ(), 80, 1.5, 1, 1.5, 0.15);
        level.playSound(null, dead.blockPosition(), SoundEvents.GLASS_BREAK, SoundSource.HOSTILE, 1.5f, 0.5f);
        for (Player player : level.getEntitiesOfClass(Player.class, dead.getBoundingBox().inflate(4))) {
            player.hurt(level.damageSources().freeze(), 6.0f);
            freeze(player, 200);
        }
    }

    @SubscribeEvent
    public static void onXp(LivingExperienceDropEvent event) {
        if (!Trait.of(event.getEntity()).isEmpty()) {
            event.setDroppedExperience(event.getDroppedExperience() * Config.ELITE_XP_MULTIPLIER.get());
        }
    }

    @SubscribeEvent
    public static void onDrops(LivingDropsEvent event) {
        LivingEntity entity = event.getEntity();
        if (!event.isRecentlyHit() || Trait.of(entity).isEmpty()) return;
        double chance = Config.ELITE_SHARD_CHANCE.get();
        if (event.getSource().getEntity() instanceof ServerPlayer killer && SkillAbilities.has(killer, SkillAbilities.SCAVENGER)) {
            chance = Math.min(1.0, chance * 2);
        }
        if (entity.getRandom().nextDouble() < chance) {
            event.getDrops().add(new ItemEntity(entity.level(), entity.getX(), entity.getY(), entity.getZ(),
                    new ItemStack(ModItems.FROST_SHARD.get())));
        }
    }

    public static void freeze(LivingEntity target, int ticks) {
        if (!target.canFreeze()) return;
        target.setTicksFrozen(Math.min(target.getTicksFrozen() + ticks, target.getTicksRequiredToFreeze() + 60));
        target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 1));
    }

    private static void summonHelpers(ServerLevel level, Mob mob) {
        EntityType<?> type = mob.getType();
        int count = 2 + mob.getRandom().nextInt(2);
        level.sendParticles(ParticleTypes.SNOWFLAKE, mob.getX(), mob.getY() + 1, mob.getZ(), 40, 1, 1, 1, 0.05);
        level.playSound(null, mob.blockPosition(), SoundEvents.EVOKER_PREPARE_SUMMON, SoundSource.HOSTILE, 1f, 0.8f);
        for (int i = 0; i < count; i++) {
            BlockPos pos = mob.blockPosition().offset(mob.getRandom().nextInt(5) - 2, 0, mob.getRandom().nextInt(5) - 2);
            var helper = type.create(level, e -> e.getPersistentData().putBoolean(MobScaling.NO_ELITE_TAG, true),
                    pos, MobSpawnType.MOB_SUMMONED, true, false);
            if (helper == null) continue;
            if (helper instanceof Mob helperMob && mob.getTarget() != null) helperMob.setTarget(mob.getTarget());
            level.addFreshEntityWithPassengers(helper);
        }
    }

    /** Used by the command to spawn a test elite. */
    public static EnumSet<Trait> parse(String csv) {
        EnumSet<Trait> set = EnumSet.noneOf(Trait.class);
        for (String part : csv.split(",")) {
            Trait t = Trait.byId(part.trim());
            if (t != null) set.add(t);
        }
        return set;
    }
}
