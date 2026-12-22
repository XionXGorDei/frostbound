package dev.frostbound.escalation.world;

import java.util.List;

import dev.frostbound.escalation.Config;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;

/** Winter epochs; start days come from the config. */
public enum Epoch {
    FIRST_SNOW, BLIZZARD, PERMAFROST, ICE_AGE, ICE_ABYSS;

    public static Epoch forDay(long day) {
        List<? extends Integer> starts = Config.EPOCH_START_DAYS.get();
        Epoch result = FIRST_SNOW;
        for (int i = 0; i < starts.size() && i + 1 < values().length; i++) {
            if (day >= starts.get(i)) result = values()[i + 1];
        }
        return result;
    }

    public String key() {
        return "epoch.frostescalation." + name().toLowerCase();
    }

    public Component title() {
        return Component.translatable(key()).withStyle(ChatFormatting.AQUA);
    }

    public Component description() {
        return Component.translatable(key() + ".desc").withStyle(ChatFormatting.GRAY);
    }
}
