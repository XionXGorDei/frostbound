package dev.frostbound.escalation.underfrost;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.underfrost.world.IceSheetFeature;
import dev.frostbound.escalation.underfrost.world.IcicleFeature;
import dev.frostbound.escalation.underfrost.world.UnderfrostSiteStructure;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Feature types the datapack JSON cannot express with vanilla ones (icicle clusters, the hummock ice sheet) and the
 * structure type of the Underfrost buildings.
 */
public final class UnderfrostFeatures {
    public static final DeferredRegister<Feature<?>> FEATURES = DeferredRegister.create(Registries.FEATURE, FrostEscalation.MODID);

    public static final DeferredHolder<Feature<?>, IcicleFeature> ICICLES =
            FEATURES.register("icicles", () -> new IcicleFeature(NoneFeatureConfiguration.CODEC));
    public static final DeferredHolder<Feature<?>, IceSheetFeature> ICE_SHEET =
            FEATURES.register("ice_sheet", () -> new IceSheetFeature(NoneFeatureConfiguration.CODEC));

    public static final DeferredRegister<StructureType<?>> STRUCTURE_TYPES =
            DeferredRegister.create(Registries.STRUCTURE_TYPE, FrostEscalation.MODID);
    public static final DeferredHolder<StructureType<?>, StructureType<UnderfrostSiteStructure>> SITE =
            STRUCTURE_TYPES.register("underfrost_site", () -> () -> UnderfrostSiteStructure.CODEC);

    private UnderfrostFeatures() {}
}
