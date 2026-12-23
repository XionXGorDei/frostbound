package dev.frostbound.escalation.client;

import dev.frostbound.escalation.net.SyncPayload;

/** Last state received from the server. Plain data, safe to reference from common code. */
public final class ClientState {
    public static boolean received;
    public static long day;
    public static int epoch;
    public static float dayProgress;
    public static boolean blizzard;
    public static int nightInDays = -1;
    public static boolean nightActive;
    /** Inside the eye of the storm around a tier 3 ruin: blizzard for this player only. */
    public static boolean localStorm;

    private ClientState() {}

    /** Forget the last server's state when leaving it. */
    public static void reset() {
        received = false;
        blizzard = false;
        nightActive = false;
        nightInDays = -1;
        localStorm = false;
    }

    /** A blizzard rages here, everywhere or just around this player. */
    public static boolean stormy() {
        return blizzard || localStorm;
    }

    public static void update(SyncPayload payload) {
        received = true;
        day = payload.day();
        epoch = payload.epoch();
        dayProgress = payload.dayProgress();
        blizzard = payload.blizzard();
        nightInDays = payload.nightInDays();
        nightActive = payload.nightActive();
    }
}
