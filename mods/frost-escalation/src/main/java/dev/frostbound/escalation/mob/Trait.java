package dev.frostbound.escalation.mob;

import java.util.ArrayList;
import java.util.EnumSet;
import java.util.List;
import java.util.Locale;

import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.LivingEntity;

/** Elite traits. Stored on the mob as a comma-separated list in persistent data. */
public enum Trait {
    ICY, ARMORED, SWIFT, TOUGH, EXPLOSIVE, SUMMONER;

    private static final String TAG = "frostescalation:traits";

    public String id() {
        return name().toLowerCase(Locale.ROOT);
    }

    public Component title() {
        return Component.translatable("trait.frostescalation." + id());
    }

    public static Trait byId(String id) {
        for (Trait t : values()) if (t.id().equals(id)) return t;
        return null;
    }

    public static EnumSet<Trait> of(LivingEntity entity) {
        EnumSet<Trait> set = EnumSet.noneOf(Trait.class);
        String raw = entity.getPersistentData().getString(TAG);
        if (raw.isEmpty()) return set;
        for (String part : raw.split(",")) {
            Trait t = byId(part);
            if (t != null) set.add(t);
        }
        return set;
    }

    public static boolean has(LivingEntity entity, Trait trait) {
        return of(entity).contains(trait);
    }

    static void store(LivingEntity entity, EnumSet<Trait> traits) {
        List<String> ids = new ArrayList<>();
        for (Trait t : traits) ids.add(t.id());
        entity.getPersistentData().putString(TAG, String.join(",", ids));
    }
}
