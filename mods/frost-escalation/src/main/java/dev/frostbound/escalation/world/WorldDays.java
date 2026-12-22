package dev.frostbound.escalation.world;

import dev.frostbound.escalation.Config;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.saveddata.SavedData;

/** Persistent world state: how long the server has been played. Stored with the overworld. */
public class WorldDays extends SavedData {
    private static final String NAME = "frostescalation";

    private long onlineTicks;
    private Epoch lastAnnouncedEpoch = Epoch.FIRST_SNOW;
    private int blizzardTicks;

    public static WorldDays get(MinecraftServer server) {
        return server.overworld().getDataStorage()
                .computeIfAbsent(new Factory<>(WorldDays::new, WorldDays::load, null), NAME);
    }

    private static WorldDays load(CompoundTag tag, HolderLookup.Provider registries) {
        WorldDays data = new WorldDays();
        data.onlineTicks = tag.getLong("onlineTicks");
        int epoch = tag.getInt("lastEpoch");
        data.lastAnnouncedEpoch = Epoch.values()[Math.min(Math.max(epoch, 0), Epoch.values().length - 1)];
        data.blizzardTicks = tag.getInt("blizzardTicks");
        return data;
    }

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        tag.putLong("onlineTicks", onlineTicks);
        tag.putInt("lastEpoch", lastAnnouncedEpoch.ordinal());
        tag.putInt("blizzardTicks", blizzardTicks);
        return tag;
    }

    public long day() {
        return onlineTicks / Config.TICKS_PER_DAY.get();
    }

    public Epoch epoch() {
        return Epoch.forDay(day());
    }

    /** Fraction of the current day that has passed, 0..1. */
    public float dayProgress() {
        int len = Config.TICKS_PER_DAY.get();
        return (onlineTicks % len) / (float) len;
    }

    void tick() {
        onlineTicks++;
        if (onlineTicks % 200 == 0) setDirty();
    }

    public void setDay(long day) {
        onlineTicks = day * Config.TICKS_PER_DAY.get();
        setDirty();
    }

    public int blizzardTicks() {
        return blizzardTicks;
    }

    public boolean blizzardActive() {
        return blizzardTicks > 0;
    }

    public void setBlizzardTicks(int ticks) {
        blizzardTicks = Math.max(ticks, 0);
        setDirty();
    }

    Epoch lastAnnouncedEpoch() {
        return lastAnnouncedEpoch;
    }

    void setLastAnnouncedEpoch(Epoch epoch) {
        lastAnnouncedEpoch = epoch;
        setDirty();
    }
}
