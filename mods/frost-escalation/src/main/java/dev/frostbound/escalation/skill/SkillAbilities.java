package dev.frostbound.escalation.skill;

import dev.frostbound.escalation.mob.Trait;
import dev.frostbound.escalation.mob.TraitEffects;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * Abilities unlocked by Pufferfish's Skills nodes. A skill adds a scoreboard tag (fb.*) to the player,
 * and these handlers check for it.
 */
public final class SkillAbilities {
    /** Blizzard frost overlay does not build up (see Blizzard). */
    public static final String THICK_BLOOD = "fb.thick_blood";
    /** Below 25% health: Regeneration II + Absorption, 3 minute cooldown. */
    public static final String SECOND_WIND = "fb.second_wind";
    /** +15% damage against elite mobs. */
    public static final String ELITE_HUNTER = "fb.elite_hunter";
    /** Elites drop Frost Shards twice as often (see TraitEffects). */
    public static final String SCAVENGER = "fb.scavenger";
    /** Water under the player's feet freezes into frosted ice. */
    public static final String ICE_WALKER = "fb.ice_walker";
    /** Melee hits freeze and slow the target. */
    public static final String FROST_STRIKE = "fb.frost_strike";

    private static final String SECOND_WIND_READY_AT = "frostescalation:second_wind_ready_at";
    private static final int SECOND_WIND_COOLDOWN = 3600;

    private SkillAbilities() {}

    public static boolean has(Player player, String ability) {
        return player.getTags().contains(ability);
    }

    @SubscribeEvent
    public static void onIncomingDamage(LivingIncomingDamageEvent event) {
        if (event.getSource().getEntity() instanceof ServerPlayer player && has(player, ELITE_HUNTER)
                && !Trait.of(event.getEntity()).isEmpty()) {
            event.setAmount(event.getAmount() * 1.15f);
        }
    }

    @SubscribeEvent
    public static void onDamage(LivingDamageEvent.Post event) {
        LivingEntity victim = event.getEntity();

        // Frost strike: only direct melee hits, not arrows.
        if (event.getSource().getEntity() instanceof ServerPlayer attacker && event.getSource().getDirectEntity() == attacker
                && victim != attacker && has(attacker, FROST_STRIKE) && victim.isAlive()) {
            TraitEffects.freeze(victim, 80);
        }

        if (victim instanceof ServerPlayer player && has(player, SECOND_WIND) && player.isAlive()
                && player.getHealth() < player.getMaxHealth() * 0.25f) {
            long now = player.level().getGameTime();
            if (now >= player.getPersistentData().getLong(SECOND_WIND_READY_AT)) {
                player.getPersistentData().putLong(SECOND_WIND_READY_AT, now + SECOND_WIND_COOLDOWN);
                player.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 100, 1));
                player.addEffect(new MobEffectInstance(MobEffects.ABSORPTION, 200, 0));
                player.level().playSound(null, player.blockPosition(), SoundEvents.TOTEM_USE, SoundSource.PLAYERS, 0.5f, 1.4f);
                player.displayClientMessage(Component.translatable("message.frostescalation.second_wind").withStyle(ChatFormatting.GOLD), true);
            }
        }
    }

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player) || !player.onGround() || player.isSpectator()
                || !has(player, ICE_WALKER)) return;
        freezeWaterAround((ServerLevel) player.level(), player);
    }

    /** Same idea as the Frost Walker enchantment: turn still water below into frosted ice that melts later. */
    private static void freezeWaterAround(ServerLevel level, ServerPlayer player) {
        BlockPos below = player.blockPosition().below();
        BlockState frosted = Blocks.FROSTED_ICE.defaultBlockState();
        int radius = 2;
        for (BlockPos pos : BlockPos.betweenClosed(below.offset(-radius, 0, -radius), below.offset(radius, 0, radius))) {
            if (pos.distSqr(below) > radius * radius) continue;
            BlockState state = level.getBlockState(pos);
            if (!state.is(Blocks.WATER) || state.getValue(LiquidBlock.LEVEL) != 0) continue;
            if (!level.getBlockState(pos.above()).isAir()) continue;
            if (!frosted.canSurvive(level, pos) || !level.isUnobstructed(frosted, pos, CollisionContext.empty())) continue;
            level.setBlockAndUpdate(pos, frosted);
            level.scheduleTick(pos.immutable(), Blocks.FROSTED_ICE, Mth.nextInt(player.getRandom(), 60, 120));
        }
    }
}
