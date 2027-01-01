package dev.frostbound.escalation;

import org.slf4j.Logger;

import com.mojang.logging.LogUtils;

import dev.frostbound.escalation.block.ModBlockEntities;
import dev.frostbound.escalation.block.ModBlocks;
import dev.frostbound.escalation.command.FrostCommand;
import dev.frostbound.escalation.item.ModItems;
import dev.frostbound.escalation.mob.MobScaling;
import dev.frostbound.escalation.mob.TraitEffects;
import dev.frostbound.escalation.net.StormPayload;
import dev.frostbound.escalation.net.SyncPayload;
import dev.frostbound.escalation.particle.ModParticles;
import dev.frostbound.escalation.ruin.ModLoot;
import dev.frostbound.escalation.ruin.ModStructures;
import dev.frostbound.escalation.ruin.OldMaps;
import dev.frostbound.escalation.ruin.Ruins;
import dev.frostbound.escalation.siege.FrostNight;
import dev.frostbound.escalation.skill.SkillAbilities;
import dev.frostbound.escalation.sound.ModSounds;
import dev.frostbound.escalation.stat.ModStats;
import dev.frostbound.escalation.underfrost.Underfrost;
import dev.frostbound.escalation.villager.WinterVillagers;
import dev.frostbound.escalation.weather.Blizzard;
import dev.frostbound.escalation.world.DayTicker;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.fml.loading.FMLEnvironment;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

@Mod(FrostEscalation.MODID)
public final class FrostEscalation {
    public static final String MODID = "frostescalation";
    public static final Logger LOGGER = LogUtils.getLogger();

    public FrostEscalation(IEventBus modBus, ModContainer container) {
        container.registerConfig(ModConfig.Type.SERVER, Config.SPEC);
        ModBlocks.BLOCKS.register(modBus);
        ModBlockEntities.BLOCK_ENTITIES.register(modBus);
        ModItems.ITEMS.register(modBus);
        ModStructures.TYPES.register(modBus);
        ModStructures.PROCESSORS.register(modBus);
        ModStructures.POOL_ELEMENTS.register(modBus);
        ModLoot.FUNCTIONS.register(modBus);
        ModStats.STATS.register(modBus);
        modBus.addListener(ModStats::setup);
        ModParticles.PARTICLES.register(modBus);
        ModSounds.SOUNDS.register(modBus);
        modBus.addListener(ModItems::addToTabs);
        modBus.addListener(FrostEscalation::registerPayloads);
        Underfrost.register(modBus, container);
        dev.frostbound.escalation.furnace.Furnaces.register(modBus, container);
        dev.frostbound.escalation.heating.Heating.register(modBus, container);
        dev.frostbound.escalation.greenhouse.Greenhouses.register(modBus, container);
        dev.frostbound.escalation.station.Stations.register(modBus, container);
        WinterVillagers.register(modBus, container);

        NeoForge.EVENT_BUS.register(DayTicker.class);
        NeoForge.EVENT_BUS.register(MobScaling.class);
        NeoForge.EVENT_BUS.register(TraitEffects.class);
        NeoForge.EVENT_BUS.register(FrostCommand.class);
        NeoForge.EVENT_BUS.register(Blizzard.class);
        NeoForge.EVENT_BUS.register(FrostNight.class);
        NeoForge.EVENT_BUS.register(SkillAbilities.class);
        NeoForge.EVENT_BUS.register(Ruins.class);
        NeoForge.EVENT_BUS.register(OldMaps.class);

        if (FMLEnvironment.dist.isClient()) {
            dev.frostbound.escalation.client.ClientSetup.init(modBus, container);
            dev.frostbound.escalation.client.underfrost.UnderfrostClient.init(modBus);
            dev.frostbound.escalation.client.furnace.FurnaceClient.init(modBus);
            dev.frostbound.escalation.client.heating.HeatingClient.init(modBus);
            dev.frostbound.escalation.client.station.StationClient.init(modBus);
        }
    }

    private static void registerPayloads(RegisterPayloadHandlersEvent event) {
        event.registrar("1").playToClient(SyncPayload.TYPE, SyncPayload.CODEC,
                (payload, ctx) -> ctx.enqueueWork(() -> dev.frostbound.escalation.client.ClientState.update(payload)))
                .playToClient(StormPayload.TYPE, StormPayload.CODEC,
                        (payload, ctx) -> ctx.enqueueWork(() -> dev.frostbound.escalation.client.ClientState.localStorm = payload.active()));
    }

    public static ResourceLocation id(String path) {
        return ResourceLocation.fromNamespaceAndPath(MODID, path);
    }
}
