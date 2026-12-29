package dev.frostbound.escalation.underfrost;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.registries.Registries;
import net.minecraft.sounds.SoundEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/** Sounds of the cryo portal, synthesised by tools/underfrost_sound.py. */
public final class UnderfrostSounds {
    public static final DeferredRegister<SoundEvent> SOUNDS = DeferredRegister.create(Registries.SOUND_EVENT, FrostEscalation.MODID);

    /** The hum of a lit portal, now and then from its blocks. */
    public static final DeferredHolder<SoundEvent, SoundEvent> PORTAL_AMBIENT = register("underfrost_portal_ambient");
    /** Swells while a player stands in the portal, client-side. */
    public static final DeferredHolder<SoundEvent, SoundEvent> PORTAL_TRIGGER = register("underfrost_portal_trigger");
    /** Arrival on the other side, sent to the travelling player only. */
    public static final DeferredHolder<SoundEvent, SoundEvent> PORTAL_TRAVEL = register("underfrost_portal_travel");
    /** A cryo frame lit by the igniter. */
    public static final DeferredHolder<SoundEvent, SoundEvent> PORTAL_IGNITE = register("underfrost_portal_ignite");

    private UnderfrostSounds() {}

    private static DeferredHolder<SoundEvent, SoundEvent> register(String name) {
        return SOUNDS.register(name, () -> SoundEvent.createVariableRangeEvent(FrostEscalation.id(name)));
    }
}
