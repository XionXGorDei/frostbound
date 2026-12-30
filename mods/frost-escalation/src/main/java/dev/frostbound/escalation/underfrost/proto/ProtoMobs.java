package dev.frostbound.escalation.underfrost.proto;

import javax.annotation.Nullable;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.underfrost.UnderfrostFluids;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.IronGolem;
import net.minecraft.world.entity.monster.Blaze;
import net.minecraft.world.entity.monster.Guardian;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.monster.Silverfish;
import net.minecraft.world.entity.monster.Slime;
import net.minecraft.world.entity.monster.Strider;
import net.minecraft.world.entity.monster.Vex;
import net.minecraft.world.entity.monster.piglin.AbstractPiglin;
import net.minecraft.world.entity.monster.piglin.Piglin;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.DyedItemColor;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.material.FluidState;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * PROTOTYPES of the Underfrost mobs (board "Стужа: мобы и босс"): each stands on the vanilla mob it is drawn from (model,
 * behaviour) so it can be looked at in game, with its look recoloured into the cold (client RecolorTextures). They never
 * spawn on their own, only from spawn eggs or /summon; their real behaviour, drops and textures come later.
 */
public final class ProtoMobs {
    public static final DeferredRegister<EntityType<?>> TYPES = DeferredRegister.create(Registries.ENTITY_TYPE, FrostEscalation.MODID);

    public static final DeferredHolder<EntityType<?>, EntityType<NitrogenSlime>> NITROGEN_SLIME = TYPES.register("nitrogen_slime",
            () -> EntityType.Builder.of(NitrogenSlime::new, MobCategory.MONSTER).immuneTo(Blocks.POWDER_SNOW)
                    .sized(0.52f, 0.52f).eyeHeight(0.325f).clientTrackingRange(10).build("nitrogen_slime"));
    public static final DeferredHolder<EntityType<?>, EntityType<FrostSpirit>> FROST_SPIRIT = TYPES.register("frost_spirit",
            () -> EntityType.Builder.of(FrostSpirit::new, MobCategory.MONSTER).fireImmune().immuneTo(Blocks.POWDER_SNOW)
                    .sized(0.4f, 0.8f).eyeHeight(0.51875f).clientTrackingRange(8).build("frost_spirit"));
    public static final DeferredHolder<EntityType<?>, EntityType<Exile>> EXILE = TYPES.register("exile",
            () -> EntityType.Builder.of(Exile::new, MobCategory.CREATURE).sized(0.6f, 1.95f).eyeHeight(1.79f)
                    .clientTrackingRange(8).build("exile"));
    public static final DeferredHolder<EntityType<?>, EntityType<NitrogenStrider>> NITROGEN_STRIDER = TYPES.register("nitrogen_strider",
            () -> EntityType.Builder.of(NitrogenStrider::new, MobCategory.CREATURE).immuneTo(Blocks.POWDER_SNOW)
                    .sized(0.9f, 1.7f).clientTrackingRange(10).build("nitrogen_strider"));
    public static final DeferredHolder<EntityType<?>, EntityType<Lurker>> LURKER = TYPES.register("lurker",
            () -> EntityType.Builder.of(Lurker::new, MobCategory.MONSTER).immuneTo(Blocks.POWDER_SNOW)
                    .sized(0.85f, 0.85f).eyeHeight(0.425f).clientTrackingRange(8).build("lurker"));
    public static final DeferredHolder<EntityType<?>, EntityType<CryoMite>> CRYO_MITE = TYPES.register("cryo_mite",
            () -> EntityType.Builder.of(CryoMite::new, MobCategory.MONSTER).immuneTo(Blocks.POWDER_SNOW)
                    .sized(0.4f, 0.3f).eyeHeight(0.13f).clientTrackingRange(8).build("cryo_mite"));
    public static final DeferredHolder<EntityType<?>, EntityType<ChainedBlaze>> CHAINED_BLAZE = TYPES.register("chained_blaze",
            () -> EntityType.Builder.of(ChainedBlaze::new, MobCategory.MONSTER).fireImmune()
                    .sized(1.25f, 1.9f).clientTrackingRange(8).build("chained_blaze"));
    public static final DeferredHolder<EntityType<?>, EntityType<OldKeeper>> OLD_KEEPER = TYPES.register("old_keeper",
            () -> EntityType.Builder.of(OldKeeper::new, MobCategory.MONSTER).sized(1.0f, 1.95f).clientTrackingRange(10).build("old_keeper"));
    public static final DeferredHolder<EntityType<?>, EntityType<WinterHeart>> WINTER_HEART = TYPES.register("winter_heart",
            () -> EntityType.Builder.of(WinterHeart::new, MobCategory.MONSTER).fireImmune().immuneTo(Blocks.POWDER_SNOW)
                    .sized(1.6f, 1.6f).clientTrackingRange(16).build("winter_heart"));
    public static final DeferredHolder<EntityType<?>, EntityType<HeartGolem>> HEART_GOLEM = TYPES.register("heart_golem",
            () -> EntityType.Builder.of(HeartGolem::new, MobCategory.MONSTER).immuneTo(Blocks.POWDER_SNOW)
                    .sized(1.95f, 3.9f).clientTrackingRange(16).build("heart_golem"));

    private ProtoMobs() {}

    public static void attributes(EntityAttributeCreationEvent event) {
        event.put(NITROGEN_SLIME.get(), Monster.createMonsterAttributes().build());
        event.put(FROST_SPIRIT.get(), Vex.createAttributes().build());
        event.put(EXILE.get(), Piglin.createAttributes().build());
        event.put(NITROGEN_STRIDER.get(), Strider.createAttributes().build());
        event.put(LURKER.get(), Guardian.createAttributes().build());
        event.put(CRYO_MITE.get(), Silverfish.createAttributes().build());
        event.put(CHAINED_BLAZE.get(), Blaze.createAttributes().add(Attributes.MAX_HEALTH, 80.0).build());
        event.put(OLD_KEEPER.get(), IronGolem.createAttributes().add(Attributes.MAX_HEALTH, 60.0).build());
        event.put(WINTER_HEART.get(), Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 600.0).add(Attributes.ARMOR, 12.0).build());
        event.put(HEART_GOLEM.get(), IronGolem.createAttributes().add(Attributes.MAX_HEALTH, 600.0).add(Attributes.ARMOR, 12.0).build());
    }

    /** Azure slime from the nitrogen shore; splits like a slime. */
    public static class NitrogenSlime extends Slime {
        public NitrogenSlime(EntityType<? extends Slime> type, Level level) {
            super(type, level);
        }

        @Override
        protected ParticleOptions getParticleType() {
            return ParticleTypes.SNOWFLAKE;
        }
    }

    /** A pale soul light of the frozen soul valley; flies like a vex, without a sword. */
    public static class FrostSpirit extends Vex {
        public FrostSpirit(EntityType<? extends Vex> type, Level level) {
            super(type, level);
        }

        @Override
        protected void populateDefaultEquipmentSlots(RandomSource random, DifficultyInstance difficulty) {}
    }

    /** A piglin driven out of a frozen bastion, wrapped in white leather, gold in hand; never turns into a zombie. */
    public static class Exile extends Piglin {
        public Exile(EntityType<? extends AbstractPiglin> type, Level level) {
            super(type, level);
            setImmuneToZombification(true);
        }

        @Override
        public SpawnGroupData finalizeSpawn(ServerLevelAccessor level, DifficultyInstance difficulty, MobSpawnType spawnType,
                                            @Nullable SpawnGroupData data) {
            SpawnGroupData result = super.finalizeSpawn(level, difficulty, spawnType, data);
            setBaby(false);
            setItemSlot(EquipmentSlot.HEAD, fur(Items.LEATHER_HELMET));
            setItemSlot(EquipmentSlot.CHEST, fur(Items.LEATHER_CHESTPLATE));
            setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.GOLD_INGOT));
            return result;
        }

        private static ItemStack fur(Item item) {
            ItemStack stack = new ItemStack(item);
            stack.set(DataComponents.DYED_COLOR, new DyedItemColor(0xE9E3D6, false));
            return stack;
        }
    }

    /** A strider that walks on liquid nitrogen instead of lava, and is never cold there. */
    public static class NitrogenStrider extends Strider {
        public NitrogenStrider(EntityType<? extends Strider> type, Level level) {
            super(type, level);
        }

        @Override
        public boolean isSuffocating() {
            return false;
        }

        @Override
        public boolean canStandOnFluid(FluidState fluid) {
            return fluid.is(FluidTags.LAVA) || fluid.getFluidType() == UnderfrostFluids.NITROGEN_TYPE.get();
        }

        @Override
        public Strider getBreedOffspring(ServerLevel level, AgeableMob otherParent) {
            return NITROGEN_STRIDER.get().create(level);
        }
    }

    /** Lies under the thin ice of the hummocks, its eye glowing through. */
    public static class Lurker extends Guardian {
        public Lurker(EntityType<? extends Guardian> type, Level level) {
            super(type, level);
        }
    }

    /** Crystal mites: swarm out of frost crystals like silverfish out of stone. */
    public static class CryoMite extends Silverfish {
        public CryoMite(EntityType<? extends Silverfish> type, Level level) {
            super(type, level);
        }
    }

    /**
     * The blaze chained in ice in the ice fortress keep: a blaze's body (the renderer draws the ice and the chains), but
     * frozen still, so no smoke, no fireballs and no gravity.
     */
    public static class ChainedBlaze extends Monster {
        public ChainedBlaze(EntityType<? extends Monster> type, Level level) {
            super(type, level);
            setNoGravity(true);
        }

        @Override
        public boolean isPushable() {
            return false;
        }

        @Override
        public float getLightLevelDependentMagicValue() {
            return 1.0f;
        }
    }

    /** Old-world copper automaton guarding a cryo station. */
    public static class OldKeeper extends IronGolem {
        public OldKeeper(EntityType<? extends IronGolem> type, Level level) {
            super(type, level);
        }
    }

    /** Heart of Winter, phase 1: the crystal heart in its shell, floating. */
    public static class WinterHeart extends Monster {
        public WinterHeart(EntityType<? extends Monster> type, Level level) {
            super(type, level);
            setNoGravity(true);
        }

        @Override
        public boolean isPushable() {
            return false;
        }

        @Override
        public boolean canFreeze() {
            return false;
        }
    }

    /** Heart of Winter, phase 2: a golem of arena ice around the heart. */
    public static class HeartGolem extends IronGolem {
        public HeartGolem(EntityType<? extends IronGolem> type, Level level) {
            super(type, level);
        }

        @Override
        public boolean canFreeze() {
            return false;
        }
    }
}
