package dev.frostbound.escalation.block;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModBlockEntities {
    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, FrostEscalation.MODID);

    @SuppressWarnings("DataFlowIssue")
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<RuinSafeBlockEntity>> RUIN_SAFE =
            BLOCK_ENTITIES.register("ruin_safe", () -> BlockEntityType.Builder.of(RuinSafeBlockEntity::new, ModBlocks.RUIN_SAFE.get()).build(null));

    private ModBlockEntities() {}
}
