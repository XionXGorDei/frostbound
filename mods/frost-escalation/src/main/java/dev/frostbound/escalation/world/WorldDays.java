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
    private long nextBlizzardAt = -1;
    private int nextBlizzardLength;
    private long nextNightDay = -1;
    private long warnedNightDay = -1;
    private boolean nightActive;
    private long nightStartTick;
    private long nightEndTick;
    private int nightWavesSpawned;
    private int nightWavesTotal;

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
        data.nextBlizzardAt = tag.contains("nextBlizzardAt") ? tag.getLong("nextBlizzardAt") : -1;
        data.nextBlizzardLength = tag.getInt("nextBlizzardLength");
        data.nextNightDay = tag.contains("nextNightDay") ? tag.getLong("nextNightDay") : -1;
        data.warnedNightDay = tag.contains("warnedNightDay") ? tag.getLong("warnedNightDay") : -1;
        data.nightActive = tag.getBoolean("nightActive");
        data.nightStartTick = tag.getLong("nightStartTick");
        data.nightEndTick = tag.getLong("nightEndTick");
        data.nightWavesSpawned = tag.getInt("nightWavesSpawned");
        data.nightWavesTotal = tag.getInt("nightWavesTotal");
        return data;
    }

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        tag.putLong("onlineTicks", onlineTicks);
        tag.putInt("lastEpoch", lastAnnouncedEpoch.ordinal());
        tag.putInt("blizzardTicks", blizzardTicks);
        tag.putLong("nextBlizzardAt", nextBlizzardAt);
        tag.putInt("nextBlizzardLength", nextBlizzardLength);
        tag.putLong("nextNightDay", nextNightDay);
        tag.putLong("warnedNightDay", warnedNightDay);
        tag.putBoolean("nightActive", nightActive);
        tag.putLong("nightStartTick", nightStartTick);
        tag.putLong("nightEndTick", nightEndTick);
        tag.putInt("nightWavesSpawned", nightWavesSpawned);
        tag.putInt("nightWavesTotal", nightWavesTotal);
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

    /** Overworld game time the next blizzard is due at (rolled ahead so the weather station can forecast it), -1 if none. */
    public long nextBlizzardAt() {
        return nextBlizzardAt;
    }

    public int nextBlizzardLength() {
        return nextBlizzardLength;
    }

    public void scheduleBlizzard(long at, int length) {
        nextBlizzardAt = at;
        nextBlizzardLength = length;
        setDirty();
    }

    // --- Frost Night ---

    /** Day on which the next Frost Night happens, or -1 if not scheduled yet. */
    public long nextNightDay() {
        return nextNightDay;
    }

    public void setNextNightDay(long day) {
        nextNightDay = day;
        setDirty();
    }

    public long warnedNightDay() {
        return warnedNightDay;
    }

    public void setWarnedNightDay(long day) {
        warnedNightDay = day;
        setDirty();
    }

    public boolean nightActive() {
        return nightActive;
    }

    public long nightStartTick() {
        return nightStartTick;
    }

    public long nightEndTick() {
        return nightEndTick;
    }

    public int nightWavesSpawned() {
        return nightWavesSpawned;
    }

    public int nightWavesTotal() {
        return nightWavesTotal;
    }

    public void beginNight(long startTick, long endTick, int waves) {
        nightActive = true;
        nightStartTick = startTick;
        nightEndTick = endTick;
        nightWavesSpawned = 0;
        nightWavesTotal = waves;
        setDirty();
    }

    public void countWave() {
        nightWavesSpawned++;
        setDirty();
    }

    public void endNight() {
        nightActive = false;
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
