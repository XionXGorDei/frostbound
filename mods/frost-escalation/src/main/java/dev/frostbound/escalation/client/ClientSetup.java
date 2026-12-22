package dev.frostbound.escalation.client;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.world.Epoch;
import net.minecraft.ChatFormatting;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.gui.ConfigurationScreen;
import net.neoforged.neoforge.client.gui.IConfigScreenFactory;
import net.neoforged.neoforge.common.ModConfigSpec;

/** Client-only wiring: HUD layer and client config. Only loaded on the physical client. */
public final class ClientSetup {
    private static final ModConfigSpec CLIENT_SPEC;
    private static final ModConfigSpec.BooleanValue HUD_ENABLED;

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();
        HUD_ENABLED = b.comment("Show the day / epoch line in the top-left corner").define("hudEnabled", true);
        CLIENT_SPEC = b.build();
    }

    private ClientSetup() {}

    public static void init(IEventBus modBus, ModContainer container) {
        container.registerConfig(ModConfig.Type.CLIENT, CLIENT_SPEC);
        container.registerExtensionPoint(IConfigScreenFactory.class, ConfigurationScreen::new);
        modBus.addListener(ClientSetup::registerLayers);
    }

    private static void registerLayers(RegisterGuiLayersEvent event) {
        event.registerAboveAll(FrostEscalation.id("hud"), ClientSetup::renderHud);
    }

    private static void renderHud(GuiGraphics graphics, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (!ClientState.received || !HUD_ENABLED.get() || mc.options.hideGui || mc.getDebugOverlay().showDebugScreen()) return;
        Epoch epoch = Epoch.values()[Math.min(Math.max(ClientState.epoch, 0), Epoch.values().length - 1)];
        Component line = Component.literal("❄ ").withStyle(ChatFormatting.AQUA)
                .append(Component.translatable("hud.frostescalation.day", ClientState.day).withStyle(ChatFormatting.WHITE))
                .append(Component.literal(" · ").withStyle(ChatFormatting.DARK_GRAY))
                .append(Component.translatable(epoch.key()).withStyle(ChatFormatting.AQUA));
        graphics.drawString(mc.font, line, 4, 4, 0xFFFFFF, true);
        // Thin bar showing how much of the current day has passed.
        int width = mc.font.width(line);
        graphics.fill(4, 14, 4 + width, 15, 0x60000000);
        graphics.fill(4, 14, 4 + Math.round(width * ClientState.dayProgress), 15, 0xC07FD8FF);
    }
}
