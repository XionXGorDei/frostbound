package dev.frostbound.escalation.underfrost;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.registries.Registries;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.level.pathfinder.PathType;
import net.neoforged.neoforge.common.SoundActions;
import net.neoforged.neoforge.fluids.BaseFlowingFluid;
import net.neoforged.neoforge.fluids.FluidType;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

/**
 * Liquid nitrogen: the sea of the Underfrost. Nobody swims in it (you sink and walk the bottom), it freezes and hurts
 * (UnderfrostEvents), mobs path around it like lava. Rendered with the vanilla water textures tinted pale cyan.
 */
public final class UnderfrostFluids {
    public static final DeferredRegister<FluidType> TYPES = DeferredRegister.create(NeoForgeRegistries.Keys.FLUID_TYPES, FrostEscalation.MODID);
    public static final DeferredRegister<Fluid> FLUIDS = DeferredRegister.create(Registries.FLUID, FrostEscalation.MODID);

    public static final DeferredHolder<FluidType, FluidType> NITROGEN_TYPE = TYPES.register("liquid_nitrogen", () -> new FluidType(
            FluidType.Properties.create()
                    .descriptionId("block.frostescalation.liquid_nitrogen")
                    .canSwim(false).canDrown(false).canPushEntity(true).supportsBoating(false).canHydrate(false)
                    .canExtinguish(true).canConvertToSource(false)
                    .density(808).viscosity(160).temperature(77).lightLevel(10)
                    .motionScale(0.009).fallDistanceModifier(0f)
                    .pathType(PathType.LAVA).adjacentPathType(PathType.DANGER_OTHER)
                    .sound(SoundActions.BUCKET_FILL, SoundEvents.BUCKET_FILL_POWDER_SNOW)
                    .sound(SoundActions.BUCKET_EMPTY, SoundEvents.BUCKET_EMPTY_POWDER_SNOW)
                    .sound(SoundActions.FLUID_VAPORIZE, SoundEvents.FIRE_EXTINGUISH)));

    public static final DeferredHolder<Fluid, BaseFlowingFluid.Source> SOURCE = FLUIDS.register("liquid_nitrogen",
            () -> new BaseFlowingFluid.Source(properties()));
    public static final DeferredHolder<Fluid, BaseFlowingFluid.Flowing> FLOWING = FLUIDS.register("flowing_liquid_nitrogen",
            () -> new BaseFlowingFluid.Flowing(properties()));

    private UnderfrostFluids() {}

    private static BaseFlowingFluid.Properties properties() {
        return new BaseFlowingFluid.Properties(NITROGEN_TYPE, SOURCE, FLOWING)
                .bucket(UnderfrostItems.NITROGEN_BUCKET)
                .block(UnderfrostBlocks.LIQUID_NITROGEN)
                .slopeFindDistance(4).levelDecreasePerBlock(1).tickRate(5);
    }
}
