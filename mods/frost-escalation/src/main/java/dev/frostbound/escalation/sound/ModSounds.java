package dev.frostbound.escalation.sound;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.registries.Registries;
import net.minecraft.sounds.SoundEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/** Blizzard sounds, synthesised by tools/blizzard_sound.py. */
public final class ModSounds {
    public static final DeferredRegister<SoundEvent> SOUNDS = DeferredRegister.create(Registries.SOUND_EVENT, FrostEscalation.MODID);

    /** Looping howl, played client-side while a blizzard is on. */
    public static final DeferredHolder<SoundEvent, SoundEvent> BLIZZARD_WIND = register("blizzard_wind");
    /** A single gust, from the direction the wind blows from. */
    public static final DeferredHolder<SoundEvent, SoundEvent> BLIZZARD_GUST = register("blizzard_gust");

    private ModSounds() {}

    private static DeferredHolder<SoundEvent, SoundEvent> register(String name) {
        return SOUNDS.register(name, () -> SoundEvent.createVariableRangeEvent(FrostEscalation.id(name)));
    }
}
