package dev.frostbound.escalation.stat;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.stats.StatFormatter;
import net.minecraft.stats.Stats;
import net.neoforged.fml.event.lifecycle.FMLCommonSetupEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/** Custom statistics, usable as FTB Quests stat tasks. */
public final class ModStats {
    public static final DeferredRegister<ResourceLocation> STATS = DeferredRegister.create(Registries.CUSTOM_STAT, FrostEscalation.MODID);

    public static final DeferredHolder<ResourceLocation, ResourceLocation> RUINS_FOUND =
            STATS.register("ruins_found", () -> FrostEscalation.id("ruins_found"));

    private ModStats() {}

    public static void setup(FMLCommonSetupEvent event) {
        event.enqueueWork(() -> Stats.CUSTOM.get(RUINS_FOUND.get(), StatFormatter.DEFAULT));
    }
}
