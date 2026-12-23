package dev.frostbound.escalation.ruin;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.storage.loot.functions.LootItemFunctionType;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModLoot {
    public static final DeferredRegister<LootItemFunctionType<?>> FUNCTIONS =
            DeferredRegister.create(Registries.LOOT_FUNCTION_TYPE, FrostEscalation.MODID);

    public static final DeferredHolder<LootItemFunctionType<?>, LootItemFunctionType<RuinMapFunction>> RUIN_MAP =
            FUNCTIONS.register("ruin_map", () -> new LootItemFunctionType<>(RuinMapFunction.CODEC));

    private ModLoot() {}
}
