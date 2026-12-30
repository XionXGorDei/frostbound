package dev.frostbound.escalation.villager;

import java.util.function.Supplier;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.Registries;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.npc.VillagerType;
import net.minecraft.world.level.biome.Biome;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.datamaps.builtin.BiomeVillagerType;
import net.neoforged.neoforge.registries.datamaps.builtin.NeoForgeDataMaps;

/**
 * The three winter villager types. Their ids are a contract with the village templates: taiga (log cabins), tundra
 * (low stone and turf houses, fishermen) and settler (survivors around a boiler of old sheets and pipes).
 * Biomes are tied to them by the NeoForge data map neoforge:villager_types (our three biome tags
 * frostescalation:villager_type/*); VillagerTypeMixin makes that mapping the final word of VillagerType.byBiome.
 */
public final class WinterTypes {
    public static final DeferredRegister<VillagerType> TYPES = DeferredRegister.create(Registries.VILLAGER_TYPE, FrostEscalation.MODID);

    public static final DeferredHolder<VillagerType, VillagerType> TAIGA = TYPES.register("taiga", () -> new VillagerType("frostescalation:taiga"));
    public static final DeferredHolder<VillagerType, VillagerType> TUNDRA = TYPES.register("tundra", () -> new VillagerType("frostescalation:tundra"));
    public static final DeferredHolder<VillagerType, VillagerType> SETTLER = TYPES.register("settler", () -> new VillagerType("frostescalation:settler"));

    private WinterTypes() {}

    public static boolean isWinter(VillagerType type) {
        return type == TAIGA.get() || type == TUNDRA.get() || type == SETTLER.get();
    }

    /**
     * The type a biome gives to spawned and summoned villagers and zombie villagers. The data map wins over everything
     * else (Lithostitched hands Regions Unexplored biomes to vanilla types by its own tags); a biome nobody mapped to a
     * winter type gets the winter cousin of whatever vanilla type it would have had.
     */
    public static VillagerType forBiome(Holder<Biome> biome, VillagerType original) {
        BiomeVillagerType mapped = biome.getData(NeoForgeDataMaps.VILLAGER_TYPES);
        if (mapped != null && isWinter(mapped.type())) return mapped.type();
        if (isWinter(original)) return original;
        return cousin(original);
    }

    /**
     * The type of a newborn (VillagerBreedMixin). Vanilla gives it the biome's type half of the time, so a village near
     * another biome slowly changes its people; a child of winter parents takes the type of one of them instead.
     */
    public static VillagerType forChild(VillagerType own, VillagerType partner, RandomSource random, Supplier<VillagerType> biome) {
        boolean a = isWinter(own), b = isWinter(partner);
        if (a && b) return random.nextBoolean() ? own : partner;
        if (a) return own;
        if (b) return partner;
        return biome.get();
    }

    /** Winter cousin of a vanilla type; other mods' types stay as they are. */
    public static VillagerType cousin(VillagerType type) {
        if (type == VillagerType.TAIGA || type == VillagerType.JUNGLE) return TAIGA.get();
        if (type == VillagerType.DESERT) return SETTLER.get();
        if (type == VillagerType.SNOW || type == VillagerType.PLAINS || type == VillagerType.SAVANNA || type == VillagerType.SWAMP) {
            return TUNDRA.get();
        }
        return type;
    }
}
