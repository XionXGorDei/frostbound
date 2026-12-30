package dev.frostbound.escalation.villager;

import it.unimi.dsi.fastutil.longs.LongOpenHashSet;
import it.unimi.dsi.fastutil.longs.LongSet;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.saveddata.SavedData;

/** Start chunks of the structures that villagers' maps already point to: every map leads somewhere new. */
final class MapTargets extends SavedData {
    private static final String NAME = "frostescalation_map_targets";
    private final LongSet taken = new LongOpenHashSet();

    static MapTargets get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(new SavedData.Factory<>(MapTargets::new, MapTargets::load), NAME);
    }

    boolean isTaken(ChunkPos chunk) {
        return taken.contains(chunk.toLong());
    }

    void take(ChunkPos chunk) {
        if (taken.add(chunk.toLong())) setDirty();
    }

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        tag.putLongArray("taken", taken.toLongArray());
        return tag;
    }

    private static MapTargets load(CompoundTag tag, HolderLookup.Provider registries) {
        MapTargets targets = new MapTargets();
        for (long key : tag.getLongArray("taken")) targets.taken.add(key);
        return targets;
    }
}
