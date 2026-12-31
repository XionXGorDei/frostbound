package dev.frostbound.escalation.underfrost;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.underfrost.beast.BeastAnims;
import dev.frostbound.escalation.underfrost.beast.BeastSounds;
import dev.frostbound.escalation.underfrost.beast.Beasts;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.dimension.DimensionType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.fml.event.lifecycle.FMLCommonSetupEvent;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.NeoForgeMod;
import net.neoforged.neoforge.fluids.FluidInteractionRegistry;
import net.neoforged.neoforge.fluids.FluidInteractionRegistry.InteractionInformation;

/**
 * The Underfrost (Нижняя Стужа): a frozen dimension under the world, reached through a cryo frame portal. Terrain,
 * biomes and decorations are datapack JSON written by tools/underfrost_datagen.py; this class wires the code side.
 */
public final class Underfrost {
    public static final ResourceKey<Level> LEVEL = ResourceKey.create(Registries.DIMENSION, FrostEscalation.id("underfrost"));
    public static final ResourceKey<DimensionType> TYPE = ResourceKey.create(Registries.DIMENSION_TYPE, FrostEscalation.id("underfrost"));
    public static final ResourceKey<Biome> ICE_HUMMOCKS = ResourceKey.create(Registries.BIOME, FrostEscalation.id("ice_hummocks"));
    public static final ResourceKey<Biome> SOUL_VALLEY = ResourceKey.create(Registries.BIOME, FrostEscalation.id("frozen_soul_valley"));

    private Underfrost() {}

    public static void register(IEventBus modBus, ModContainer container) {
        container.registerConfig(ModConfig.Type.SERVER, UnderfrostConfig.SPEC, "frostescalation-underfrost-server.toml");
        UnderfrostFluids.TYPES.register(modBus);
        UnderfrostFluids.FLUIDS.register(modBus);
        UnderfrostBlocks.BLOCKS.register(modBus);
        UnderfrostItems.ITEMS.register(modBus);
        UnderfrostItems.TABS.register(modBus);
        UnderfrostBlocks.BLOCK_ENTITIES.register(modBus);
        UnderfrostBlocks.POI_TYPES.register(modBus);
        UnderfrostEntities.TYPES.register(modBus);
        Beasts.TYPES.register(modBus);
        BeastSounds.SOUNDS.register(modBus);
        modBus.addListener(Beasts::attributes);
        UnderfrostFeatures.FEATURES.register(modBus);
        UnderfrostFeatures.STRUCTURE_TYPES.register(modBus);
        UnderfrostSounds.SOUNDS.register(modBus);
        modBus.addListener(UnderfrostEntities::attributes);
        modBus.addListener(UnderfrostEntities::spawnPlacements);
        modBus.addListener(Underfrost::setup);
        NeoForge.EVENT_BUS.register(UnderfrostEvents.class);
        NeoForge.EVENT_BUS.addListener(BeastAnims::onDamage);
        NeoForge.EVENT_BUS.addListener(UnderfrostCommands::register);
    }

    private static void setup(FMLCommonSetupEvent event) {
        event.enqueueWork(() -> {
            // Lava meeting nitrogen sets into obsidian (cobblestone where it flows); water meeting it freezes.
            FluidInteractionRegistry.addInteraction(NeoForgeMod.LAVA_TYPE.value(), new InteractionInformation(
                    UnderfrostFluids.NITROGEN_TYPE.get(),
                    fluid -> fluid.isSource() ? Blocks.OBSIDIAN.defaultBlockState() : Blocks.COBBLESTONE.defaultBlockState()));
            FluidInteractionRegistry.addInteraction(NeoForgeMod.WATER_TYPE.value(), new InteractionInformation(
                    UnderfrostFluids.NITROGEN_TYPE.get(),
                    fluid -> fluid.isSource() ? Blocks.ICE.defaultBlockState() : Blocks.SNOW_BLOCK.defaultBlockState()));
        });
    }

    public static boolean is(Level level) {
        return level.dimension() == LEVEL;
    }
}
