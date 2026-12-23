package dev.frostbound.escalation.mob;

import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumSet;
import java.util.List;

import dev.frostbound.escalation.Config;
import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.ruin.RuinStructure;
import dev.frostbound.escalation.ruin.Ruins;
import dev.frostbound.escalation.world.WorldDays;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Enemy;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.common.Tags;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;

/** Applies day-based attribute bonuses and rolls elite traits when a hostile mob first appears. */
public final class MobScaling {
    private static final String SCALED_TAG = "frostescalation:scaled";
    /** Set on mobs that must not become elite (summoned helpers, siege fodder that rolls its own traits). */
    public static final String NO_ELITE_TAG = "frostescalation:no_elite";

    private static final ResourceLocation HEALTH = FrostEscalation.id("day_health");
    private static final ResourceLocation DAMAGE = FrostEscalation.id("day_damage");
    private static final ResourceLocation ARMOR = FrostEscalation.id("day_armor");
    private static final ResourceLocation SPEED = FrostEscalation.id("day_speed");
    private static final ResourceLocation FOLLOW = FrostEscalation.id("day_follow");
    private static final ResourceLocation KNOCKBACK = FrostEscalation.id("day_knockback");
    private static final ResourceLocation ELITE_ARMOR = FrostEscalation.id("elite_armor");
    private static final ResourceLocation ELITE_KNOCKBACK = FrostEscalation.id("elite_knockback");
    private static final ResourceLocation ELITE_SPEED = FrostEscalation.id("elite_speed");
    private static final ResourceLocation ELITE_HEALTH = FrostEscalation.id("elite_health");

    private MobScaling() {}

    @SubscribeEvent
    public static void onJoin(EntityJoinLevelEvent event) {
        if (event.loadedFromDisk() || !(event.getLevel() instanceof ServerLevel level)) return;
        if (!(event.getEntity() instanceof Mob mob) || !(mob instanceof Enemy)) return;
        if (mob.getPersistentData().getBoolean(SCALED_TAG)) return;
        String id = BuiltInRegistries.ENTITY_TYPE.getKey(mob.getType()).toString();
        if (Config.SCALING_BLACKLIST.get().contains(id)) return;

        mob.getPersistentData().putBoolean(SCALED_TAG, true);
        WorldDays data = WorldDays.get(level.getServer());
        long day = data.day();
        boolean boss = mob.getType().is(Tags.EntityTypes.BOSSES) || Config.EXTRA_BOSSES.get().contains(id);
        applyDayBonus(mob, day, boss ? Config.BOSS_FACTOR.get() : 1.0);

        if (!boss && !mob.getPersistentData().getBoolean(NO_ELITE_TAG)) {
            int maxTraits = maxTraits(data.epoch().ordinal());
            double chance = eliteChance(day);
            int bonusTraits = 0;
            RuinStructure ruin = Ruins.ruinAt(level, mob.blockPosition());
            if (ruin != null) {
                chance *= Config.RUIN_ELITE_MULTIPLIER.get();
                if (ruin.tier() >= 3) bonusTraits = 1;
            }
            if (maxTraits > 0 && mob.getRandom().nextDouble() < chance) {
                makeElite(mob, rollTraits(mob.getRandom(), 1 + mob.getRandom().nextInt(maxTraits) + bonusTraits));
            }
        }
    }

    public static void applyDayBonus(Mob mob, long day, double factor) {
        add(mob, Attributes.MAX_HEALTH, HEALTH, factor * Math.min(day * Config.HEALTH_PER_DAY.get(), Config.HEALTH_CAP.get()), AttributeModifier.Operation.ADD_MULTIPLIED_BASE);
        add(mob, Attributes.ATTACK_DAMAGE, DAMAGE, factor * Math.min(day * Config.DAMAGE_PER_DAY.get(), Config.DAMAGE_CAP.get()), AttributeModifier.Operation.ADD_MULTIPLIED_BASE);
        add(mob, Attributes.ARMOR, ARMOR, factor * Math.min(day * Config.ARMOR_PER_DAY.get(), Config.ARMOR_CAP.get()), AttributeModifier.Operation.ADD_VALUE);
        add(mob, Attributes.MOVEMENT_SPEED, SPEED, factor * Math.min(day * Config.SPEED_PER_DAY.get(), Config.SPEED_CAP.get()), AttributeModifier.Operation.ADD_MULTIPLIED_BASE);
        add(mob, Attributes.FOLLOW_RANGE, FOLLOW, factor * Math.min(day * Config.FOLLOW_PER_DAY.get(), Config.FOLLOW_CAP.get()), AttributeModifier.Operation.ADD_MULTIPLIED_BASE);
        add(mob, Attributes.KNOCKBACK_RESISTANCE, KNOCKBACK, factor * Math.min(day * Config.KNOCKBACK_PER_DAY.get(), Config.KNOCKBACK_CAP.get()), AttributeModifier.Operation.ADD_VALUE);
        mob.setHealth(mob.getMaxHealth());
    }

    public static void makeElite(Mob mob, EnumSet<Trait> traits) {
        if (traits.isEmpty()) return;
        Trait.store(mob, traits);
        if (traits.contains(Trait.ARMORED)) {
            add(mob, Attributes.ARMOR, ELITE_ARMOR, 10, AttributeModifier.Operation.ADD_VALUE);
            add(mob, Attributes.KNOCKBACK_RESISTANCE, ELITE_KNOCKBACK, 0.5, AttributeModifier.Operation.ADD_VALUE);
        }
        if (traits.contains(Trait.SWIFT)) {
            add(mob, Attributes.MOVEMENT_SPEED, ELITE_SPEED, 0.35, AttributeModifier.Operation.ADD_MULTIPLIED_BASE);
        }
        if (traits.contains(Trait.TOUGH)) {
            add(mob, Attributes.MAX_HEALTH, ELITE_HEALTH, 0.5, AttributeModifier.Operation.ADD_MULTIPLIED_BASE);
        }
        mob.setHealth(mob.getMaxHealth());

        MutableComponent name = Component.empty().append(mob.getType().getDescription()).append(" ❄ ");
        boolean first = true;
        for (Trait t : traits) {
            if (!first) name.append(" · ");
            name.append(t.title());
            first = false;
        }
        mob.setCustomName(name.withStyle(ChatFormatting.AQUA));
        mob.setCustomNameVisible(true);
    }

    public static EnumSet<Trait> rollTraits(RandomSource random, int count) {
        List<Trait> pool = new ArrayList<>(List.of(Trait.values()));
        Collections.shuffle(pool, new java.util.Random(random.nextLong()));
        EnumSet<Trait> result = EnumSet.noneOf(Trait.class);
        for (int i = 0; i < Math.min(count, pool.size()); i++) result.add(pool.get(i));
        return result;
    }

    public static double eliteChance(long day) {
        int start = Config.ELITE_START_DAY.get();
        if (day < start) return 0;
        int max = Math.max(Config.ELITE_MAX_DAY.get(), start + 1);
        double t = Mth.clamp((day - start) / (double) (max - start), 0, 1);
        return Mth.lerp(t, Config.ELITE_START_CHANCE.get(), Config.ELITE_MAX_CHANCE.get());
    }

    public static int maxTraits(int epoch) {
        List<? extends Integer> list = Config.ELITE_TRAITS_PER_EPOCH.get();
        if (list.isEmpty()) return 0;
        return list.get(Math.min(epoch, list.size() - 1));
    }

    private static void add(Mob mob, Holder<Attribute> attribute, ResourceLocation id, double amount, AttributeModifier.Operation op) {
        if (amount <= 0) return;
        AttributeInstance instance = mob.getAttribute(attribute);
        if (instance == null || instance.hasModifier(id)) return;
        instance.addPermanentModifier(new AttributeModifier(id, amount, op));
    }
}
