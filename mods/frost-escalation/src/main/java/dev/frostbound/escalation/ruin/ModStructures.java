package dev.frostbound.escalation.ruin;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.minecraft.world.level.levelgen.structure.pools.StructurePoolElementType;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessorType;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class ModStructures {
    public static final DeferredRegister<StructureType<?>> TYPES = DeferredRegister.create(Registries.STRUCTURE_TYPE, FrostEscalation.MODID);
    public static final DeferredRegister<StructureProcessorType<?>> PROCESSORS =
            DeferredRegister.create(Registries.STRUCTURE_PROCESSOR, FrostEscalation.MODID);
    public static final DeferredRegister<StructurePoolElementType<?>> POOL_ELEMENTS =
            DeferredRegister.create(Registries.STRUCTURE_POOL_ELEMENT, FrostEscalation.MODID);

    public static final DeferredHolder<StructureType<?>, StructureType<RuinStructure>> RUIN =
            TYPES.register("ruin", () -> () -> RuinStructure.CODEC);
    public static final DeferredHolder<StructureProcessorType<?>, StructureProcessorType<RuinDecayProcessor>> RUIN_DECAY =
            PROCESSORS.register("ruin_decay", () -> () -> RuinDecayProcessor.CODEC);
    public static final DeferredHolder<StructureType<?>, StructureType<SettlementStructure>> SETTLEMENT =
            TYPES.register("settlement", () -> () -> SettlementStructure.CODEC);
    public static final DeferredHolder<StructureProcessorType<?>, StructureProcessorType<DerelictProcessor>> DERELICT =
            PROCESSORS.register("derelict", () -> () -> DerelictProcessor.CODEC);
    public static final DeferredHolder<StructurePoolElementType<?>, StructurePoolElementType<LimitedPoolElement>> LIMITED =
            POOL_ELEMENTS.register("limited", () -> () -> LimitedPoolElement.CODEC);

    private ModStructures() {}
}
