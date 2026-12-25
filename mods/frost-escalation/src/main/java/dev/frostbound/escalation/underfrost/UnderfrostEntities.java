package dev.frostbound.escalation.underfrost;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.underfrost.entity.FrostSkeleton;
import dev.frostbound.escalation.underfrost.entity.FrostWraith;
import dev.frostbound.escalation.underfrost.entity.IceCharge;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.SpawnPlacementTypes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.Heightmap;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.event.entity.RegisterSpawnPlacementsEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class UnderfrostEntities {
    public static final DeferredRegister<EntityType<?>> TYPES = DeferredRegister.create(Registries.ENTITY_TYPE, FrostEscalation.MODID);

    public static final DeferredHolder<EntityType<?>, EntityType<FrostSkeleton>> FROST_SKELETON = TYPES.register("frost_skeleton",
            () -> EntityType.Builder.of(FrostSkeleton::new, MobCategory.MONSTER).immuneTo(Blocks.POWDER_SNOW)
                    .sized(0.7f, 2.4f).eyeHeight(2.1f).ridingOffset(-0.875f).clientTrackingRange(8).build("frost_skeleton"));
    public static final DeferredHolder<EntityType<?>, EntityType<FrostWraith>> FROST_WRAITH = TYPES.register("frost_wraith",
            () -> EntityType.Builder.of(FrostWraith::new, MobCategory.MONSTER).immuneTo(Blocks.POWDER_SNOW)
                    .sized(2.0f, 2.0f).eyeHeight(1.3f).clientTrackingRange(10).build("frost_wraith"));
    public static final DeferredHolder<EntityType<?>, EntityType<IceCharge>> ICE_CHARGE = TYPES.register("ice_charge",
            () -> EntityType.Builder.<IceCharge>of(IceCharge::new, MobCategory.MISC).sized(0.5f, 0.5f)
                    .clientTrackingRange(4).updateInterval(10).build("ice_charge"));

    private UnderfrostEntities() {}

    static void attributes(EntityAttributeCreationEvent event) {
        event.put(FROST_SKELETON.get(), FrostSkeleton.createAttributes().build());
        event.put(FROST_WRAITH.get(), FrostWraith.createAttributes().build());
    }

    static void spawnPlacements(RegisterSpawnPlacementsEvent event) {
        event.register(FROST_SKELETON.get(), SpawnPlacementTypes.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                Monster::checkMonsterSpawnRules, RegisterSpawnPlacementsEvent.Operation.REPLACE);
        event.register(FROST_WRAITH.get(), SpawnPlacementTypes.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                FrostWraith::checkWraithSpawnRules, RegisterSpawnPlacementsEvent.Operation.REPLACE);
    }
}
