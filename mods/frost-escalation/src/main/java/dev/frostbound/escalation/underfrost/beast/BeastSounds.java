package dev.frostbound.escalation.underfrost.beast;

import java.util.HashMap;
import java.util.Map;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.registries.Registries;
import net.minecraft.sounds.SoundEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Sounds of the beasts: "beast.&lt;mob&gt;.&lt;sound&gt;" in sounds.json, written by tools/mobs/sounds.py (vanilla files
 * re-pitched and mixed, plus our synthesised ice, crystal and heart sounds). The names here must match that script.
 */
public final class BeastSounds {
    public static final DeferredRegister<SoundEvent> SOUNDS = DeferredRegister.create(Registries.SOUND_EVENT, FrostEscalation.MODID);
    private static final Map<String, DeferredHolder<SoundEvent, SoundEvent>> BY_NAME = new HashMap<>();
    private static final String[] NAMES = {
            "lurker.ambient", "lurker.hurt", "lurker.death", "lurker.bite", "lurker.step", "nitrogen_slime.squish",
            "nitrogen_slime.hurt", "nitrogen_slime.death", "nitrogen_slime.freeze", "frost_spirit.ambient",
            "frost_spirit.charge", "frost_spirit.hurt", "frost_spirit.death", "exile.ambient", "exile.angry", "exile.hurt",
            "exile.death", "nitrogen_strider.ambient", "nitrogen_strider.hurt", "nitrogen_strider.death",
            "nitrogen_strider.step", "cryo_mite.ambient", "cryo_mite.hurt", "cryo_mite.death", "cryo_mite.step",
            "chained_blaze.ambient", "chained_blaze.ambient_free", "chained_blaze.hurt_ice", "chained_blaze.hurt",
            "chained_blaze.death", "chained_blaze.break_free", "chained_blaze.shoot", "old_keeper.ambient",
            "old_keeper.hurt", "old_keeper.death", "old_keeper.step", "old_keeper.shoot", "winter_heart.ambient",
            "winter_heart.hurt", "winter_heart.death", "winter_heart.shoot", "heart_golem.ambient", "heart_golem.hurt",
            "heart_golem.death", "heart_golem.collapse", "heart_golem.step", "heart_golem.slam", "heart_golem.rise",
            "heart_golem.roar"
    };

    static {
        for (String name : NAMES) {
            String id = "beast." + name;
            BY_NAME.put(name, SOUNDS.register(id, () -> SoundEvent.createVariableRangeEvent(FrostEscalation.id(id))));
        }
    }

    private BeastSounds() {}

    /** The sound "beast.&lt;name&gt;", e.g. get("lurker.bite"). */
    public static SoundEvent get(String name) {
        DeferredHolder<SoundEvent, SoundEvent> holder = BY_NAME.get(name);
        if (holder == null) throw new IllegalArgumentException("no beast sound " + name);
        return holder.get();
    }
}
