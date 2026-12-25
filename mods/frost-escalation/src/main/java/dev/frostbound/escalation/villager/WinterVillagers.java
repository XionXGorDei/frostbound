package dev.frostbound.escalation.villager;

import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.npc.VillagerData;
import net.minecraft.world.entity.npc.VillagerDataHolder;
import net.minecraft.world.entity.npc.VillagerType;
import net.minecraft.world.level.biome.Biome;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.TagsUpdatedEvent;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;

/**
 * Winter villagers (docs/frost-escalation.md 1.17): three villager types in warm clothes, every biome tied to one of
 * them, villagers of vanilla types dressed for the winter when they appear, and trade tables of the setting.
 * The textures are drawn by tools/villager_art.py.
 */
public final class WinterVillagers {
    private WinterVillagers() {}

    public static void register(IEventBus modBus, ModContainer container) {
        container.registerConfig(ModConfig.Type.SERVER, VillagersConfig.SPEC, "frostescalation-villagers-server.toml");
        WinterTypes.TYPES.register(modBus);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, WinterVillagers::onDataLoaded);
        NeoForge.EVENT_BUS.addListener(WinterVillagers::onJoin);
        NeoForge.EVENT_BUS.addListener(VillagerCommands::register);
        NeoForge.EVENT_BUS.addListener(PendingMaps::tick);
        NeoForge.EVENT_BUS.addListener(PendingMaps::onInteract);
        NeoForge.EVENT_BUS.addListener(PendingMaps::onServerStarting);
        NeoForge.EVENT_BUS.addListener(PendingMaps::onServerStopping);
    }

    /** After NeoForge and every mod have built the trade lists of this data load, ours replace or extend them. */
    private static void onDataLoaded(TagsUpdatedEvent event) {
        if (event.getUpdateCause() == TagsUpdatedEvent.UpdateCause.SERVER_DATA_LOAD) WinterTrades.apply(event.getRegistryAccess());
    }

    /** Villagers and zombie villagers of vanilla types (old vanilla villages, older worlds) get the winter type of their biome. */
    private static void onJoin(EntityJoinLevelEvent event) {
        if (event.getLevel().isClientSide() || !(event.getEntity() instanceof VillagerDataHolder holder)) return;
        VillagerData data = holder.getVillagerData();
        VillagerType type = data.getType();
        if (WinterTypes.isWinter(type) || !VillagersConfig.convertVanillaTypes()) return;
        ResourceLocation key = BuiltInRegistries.VILLAGER_TYPE.getKey(type);
        if (!ResourceLocation.DEFAULT_NAMESPACE.equals(key.getNamespace())) return;
        Holder<Biome> biome = event.getLevel().getBiome(event.getEntity().blockPosition());
        VillagerType winter = WinterTypes.forBiome(biome, type);
        if (winter != type) holder.setVillagerData(data.setType(winter));
    }
}
