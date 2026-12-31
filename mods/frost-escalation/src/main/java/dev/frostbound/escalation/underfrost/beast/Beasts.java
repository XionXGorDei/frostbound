package dev.frostbound.escalation.underfrost.beast;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.monster.Silverfish;
import net.minecraft.world.entity.monster.Strider;
import net.minecraft.world.entity.monster.Vex;
import net.minecraft.world.level.block.Blocks;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * The beasts of the Underfrost with their own models and animations (GeckoLib; geometry, textures and animations are
 * written by tools/mobs/*.py). For now they come only from spawn eggs and /summon: natural spawns once their behaviour is
 * final.
 */
public final class Beasts {
    public static final DeferredRegister<EntityType<?>> TYPES = DeferredRegister.create(Registries.ENTITY_TYPE, FrostEscalation.MODID);

    public static final DeferredHolder<EntityType<?>, EntityType<Lurker>> LURKER = TYPES.register("lurker",
            () -> EntityType.Builder.of(Lurker::new, MobCategory.MONSTER).immuneTo(Blocks.POWDER_SNOW)
                    .sized(1.4f, 0.8f).eyeHeight(0.6f).clientTrackingRange(10).build("lurker"));
    public static final DeferredHolder<EntityType<?>, EntityType<NitrogenSlime>> NITROGEN_SLIME = TYPES.register("nitrogen_slime",
            () -> EntityType.Builder.of(NitrogenSlime::new, MobCategory.MONSTER).immuneTo(Blocks.POWDER_SNOW)
                    .sized(0.52f, 0.52f).eyeHeight(0.325f).clientTrackingRange(10).build("nitrogen_slime"));
    public static final DeferredHolder<EntityType<?>, EntityType<FrostSpirit>> FROST_SPIRIT = TYPES.register("frost_spirit",
            () -> EntityType.Builder.of(FrostSpirit::new, MobCategory.MONSTER).fireImmune().immuneTo(Blocks.POWDER_SNOW)
                    .sized(0.6f, 1.0f).eyeHeight(0.8f).clientTrackingRange(8).build("frost_spirit"));
    public static final DeferredHolder<EntityType<?>, EntityType<Exile>> EXILE = TYPES.register("exile",
            () -> EntityType.Builder.of(Exile::new, MobCategory.CREATURE).sized(0.7f, 1.95f).eyeHeight(1.7f)
                    .clientTrackingRange(8).build("exile"));
    public static final DeferredHolder<EntityType<?>, EntityType<NitrogenStrider>> NITROGEN_STRIDER = TYPES.register("nitrogen_strider",
            () -> EntityType.Builder.of(NitrogenStrider::new, MobCategory.CREATURE).immuneTo(Blocks.POWDER_SNOW)
                    .sized(0.9f, 1.7f).clientTrackingRange(10).build("nitrogen_strider"));
    public static final DeferredHolder<EntityType<?>, EntityType<CryoMite>> CRYO_MITE = TYPES.register("cryo_mite",
            () -> EntityType.Builder.of(CryoMite::new, MobCategory.MONSTER).immuneTo(Blocks.POWDER_SNOW)
                    .sized(0.5f, 0.4f).eyeHeight(0.2f).clientTrackingRange(8).build("cryo_mite"));
    public static final DeferredHolder<EntityType<?>, EntityType<ChainedBlaze>> CHAINED_BLAZE = TYPES.register("chained_blaze",
            () -> EntityType.Builder.of(ChainedBlaze::new, MobCategory.MONSTER).fireImmune()
                    .sized(1.25f, 1.7f).eyeHeight(1.1f).clientTrackingRange(10).build("chained_blaze"));
    public static final DeferredHolder<EntityType<?>, EntityType<OldKeeper>> OLD_KEEPER = TYPES.register("old_keeper",
            () -> EntityType.Builder.of(OldKeeper::new, MobCategory.MONSTER).immuneTo(Blocks.POWDER_SNOW)
                    .sized(1.0f, 2.1f).eyeHeight(1.9f).clientTrackingRange(10).build("old_keeper"));
    public static final DeferredHolder<EntityType<?>, EntityType<WinterHeart>> WINTER_HEART = TYPES.register("winter_heart",
            () -> EntityType.Builder.of(WinterHeart::new, MobCategory.MONSTER).fireImmune().immuneTo(Blocks.POWDER_SNOW)
                    .sized(1.8f, 1.8f).eyeHeight(1.0f).clientTrackingRange(16).build("winter_heart"));
    public static final DeferredHolder<EntityType<?>, EntityType<HeartGolem>> HEART_GOLEM = TYPES.register("heart_golem",
            () -> EntityType.Builder.of(HeartGolem::new, MobCategory.MONSTER).immuneTo(Blocks.POWDER_SNOW)
                    .sized(2.4f, 4.8f).eyeHeight(4.5f).clientTrackingRange(16).build("heart_golem"));

    private Beasts() {}

    public static void attributes(EntityAttributeCreationEvent event) {
        event.put(LURKER.get(), Lurker.createAttributes().build());
        event.put(NITROGEN_SLIME.get(), Monster.createMonsterAttributes().build());
        event.put(FROST_SPIRIT.get(), Vex.createAttributes().build());
        event.put(EXILE.get(), Exile.createAttributes().build());
        event.put(NITROGEN_STRIDER.get(), Strider.createAttributes().build());
        event.put(CRYO_MITE.get(), Silverfish.createAttributes().build());
        event.put(CHAINED_BLAZE.get(), ChainedBlaze.createAttributes().build());
        event.put(OLD_KEEPER.get(), OldKeeper.createAttributes().build());
        event.put(WINTER_HEART.get(), WinterHeart.createAttributes().build());
        event.put(HEART_GOLEM.get(), HeartGolem.createAttributes().build());
    }
}
