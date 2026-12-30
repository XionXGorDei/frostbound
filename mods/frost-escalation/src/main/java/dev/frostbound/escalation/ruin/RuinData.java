package dev.frostbound.escalation.ruin;

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

import it.unimi.dsi.fastutil.longs.Long2ObjectMap;
import it.unimi.dsi.fastutil.longs.Long2ObjectOpenHashMap;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.saveddata.SavedData;

/**
 * Per-ruin state, keyed by the chunk the ruin started in: whether its guard has woken, who has found it, and which old map
 * points to it (no other map gets that ruin).
 */
public final class RuinData extends SavedData {
    private static final String NAME = "frostescalation_ruins";

    private final Long2ObjectMap<Entry> ruins = new Long2ObjectOpenHashMap<>();

    public static final class Entry {
        public boolean guarded;
        public final Set<UUID> found = new HashSet<>();
        /** The old map that points here (see OldMaps), or null. */
        public UUID map;
    }

    public static RuinData get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(new SavedData.Factory<>(RuinData::new, RuinData::load), NAME);
    }

    public Entry entry(long key) {
        return ruins.computeIfAbsent(key, k -> new Entry());
    }

    public Entry peek(long key) {
        return ruins.get(key);
    }

    public void reset(long key) {
        if (ruins.remove(key) != null) setDirty();
    }

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        ListTag list = new ListTag();
        for (Long2ObjectMap.Entry<Entry> e : ruins.long2ObjectEntrySet()) {
            CompoundTag ruin = new CompoundTag();
            ruin.putLong("chunk", e.getLongKey());
            ruin.putBoolean("guarded", e.getValue().guarded);
            ListTag found = new ListTag();
            for (UUID id : e.getValue().found) found.add(NbtUtils.createUUID(id));
            ruin.put("found", found);
            if (e.getValue().map != null) ruin.putUUID("map", e.getValue().map);
            list.add(ruin);
        }
        tag.put("ruins", list);
        return tag;
    }

    private static RuinData load(CompoundTag tag, HolderLookup.Provider registries) {
        RuinData data = new RuinData();
        for (Tag t : tag.getList("ruins", Tag.TAG_COMPOUND)) {
            CompoundTag ruin = (CompoundTag) t;
            Entry entry = data.entry(ruin.getLong("chunk"));
            entry.guarded = ruin.getBoolean("guarded");
            for (Tag id : ruin.getList("found", Tag.TAG_INT_ARRAY)) entry.found.add(NbtUtils.loadUUID(id));
            if (ruin.hasUUID("map")) entry.map = ruin.getUUID("map");
        }
        return data;
    }
}
