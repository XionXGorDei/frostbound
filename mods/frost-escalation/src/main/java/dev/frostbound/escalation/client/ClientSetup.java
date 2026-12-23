package dev.frostbound.escalation.client;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.client.particle.BlizzardParticle;
import dev.frostbound.escalation.client.particle.BlizzardParticle.Kind;
import dev.frostbound.escalation.particle.ModParticles;
import dev.frostbound.escalation.world.Epoch;
import net.minecraft.ChatFormatting;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.world.level.dimension.BuiltinDimensionTypes;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterDimensionSpecialEffectsEvent;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.event.RegisterParticleProvidersEvent;
import net.neoforged.neoforge.client.gui.ConfigurationScreen;
import net.neoforged.neoforge.client.gui.IConfigScreenFactory;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;
import net.neoforged.neoforge.common.NeoForge;

/** Client-only wiring: HUD, blizzard visuals and sound, client config. Only loaded on the physical client. */
public final class ClientSetup {
    private ClientSetup() {}

    public static void init(IEventBus modBus, ModContainer container) {
        container.registerConfig(ModConfig.Type.CLIENT, ClientConfig.SPEC);
        container.registerExtensionPoint(IConfigScreenFactory.class, ConfigurationScreen::new);
        modBus.addListener(ClientSetup::registerLayers);
        modBus.addListener(ClientSetup::registerParticles);
        modBus.addListener(ClientSetup::registerEffects);
        NeoForge.EVENT_BUS.addListener(BlizzardFx::onClientTick);
        NeoForge.EVENT_BUS.addListener(BlizzardFx::onRenderFog);
        NeoForge.EVENT_BUS.addListener(BlizzardFx::onFogColor);
        NeoForge.EVENT_BUS.addListener(FrostOverlay::onLayerPre);
        NeoForge.EVENT_BUS.addListener(FrostOverlay::onLayerPost);
        NeoForge.EVENT_BUS.addListener(ClientSetup::onLoggingOut);
    }

    private static void onLoggingOut(ClientPlayerNetworkEvent.LoggingOut event) {
        ClientState.reset();
        BlizzardFx.reset();
    }

    private static void registerLayers(RegisterGuiLayersEvent event) {
        event.registerAbove(VanillaGuiLayers.CAMERA_OVERLAYS, FrostEscalation.id("frost"), FrostOverlay::render);
        event.registerAboveAll(FrostEscalation.id("hud"), ClientSetup::renderHud);
    }

    private static void registerParticles(RegisterParticleProvidersEvent event) {
        event.registerSpriteSet(ModParticles.SNOW.get(), sprites -> new BlizzardParticle.Provider(Kind.SNOW, sprites));
        event.registerSpriteSet(ModParticles.FLAKE.get(), sprites -> new BlizzardParticle.Provider(Kind.FLAKE, sprites));
        event.registerSpriteSet(ModParticles.STREAK.get(), sprites -> new BlizzardParticle.Provider(Kind.STREAK, sprites));
        event.registerSpriteSet(ModParticles.CRYSTAL.get(), sprites -> new BlizzardParticle.Provider(Kind.CRYSTAL, sprites));
        event.registerSpriteSet(ModParticles.DRIFT.get(), sprites -> new BlizzardParticle.Provider(Kind.DRIFT, sprites));
        event.registerSpriteSet(ModParticles.BREATH.get(), sprites -> new BlizzardParticle.Provider(Kind.BREATH, sprites));
    }

    private static void registerEffects(RegisterDimensionSpecialEffectsEvent event) {
        event.register(BuiltinDimensionTypes.OVERWORLD_EFFECTS, new BlizzardEffects());
    }

    private static void renderHud(GuiGraphics graphics, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (!ClientState.received || !ClientConfig.HUD_ENABLED.get() || mc.options.hideGui || mc.getDebugOverlay().showDebugScreen()) return;
        Epoch epoch = Epoch.values()[Math.min(Math.max(ClientState.epoch, 0), Epoch.values().length - 1)];
        Component line = Component.literal("❄ ").withStyle(ChatFormatting.AQUA)
                .append(Component.translatable("hud.frostescalation.day", ClientState.day).withStyle(ChatFormatting.WHITE))
                .append(Component.literal(" · ").withStyle(ChatFormatting.DARK_GRAY))
                .append(Component.translatable(epoch.key()).withStyle(ChatFormatting.AQUA));
        if (ClientState.nightActive) {
            line = line.copy().append(Component.literal(" · ").withStyle(ChatFormatting.DARK_GRAY))
                    .append(Component.translatable("hud.frostescalation.night_active").withStyle(ChatFormatting.RED, ChatFormatting.BOLD));
        } else if (ClientState.nightInDays == 0) {
            line = line.copy().append(Component.literal(" · ").withStyle(ChatFormatting.DARK_GRAY))
                    .append(Component.translatable("hud.frostescalation.night_tonight").withStyle(ChatFormatting.RED));
        } else if (ClientState.nightInDays > 0) {
            line = line.copy().append(Component.literal(" · ").withStyle(ChatFormatting.DARK_GRAY))
                    .append(Component.translatable("hud.frostescalation.night_in", ClientState.nightInDays).withStyle(ChatFormatting.GRAY));
        }
        if (ClientState.stormy()) {
            String key = ClientState.blizzard ? "hud.frostescalation.blizzard" : "hud.frostescalation.eye_of_storm";
            line = line.copy().append(Component.literal(" · ").withStyle(ChatFormatting.DARK_GRAY))
                    .append(Component.translatable(key).withStyle(ChatFormatting.WHITE, ChatFormatting.BOLD));
        }
        graphics.drawString(mc.font, line, 4, 4, 0xFFFFFF, true);
        // Thin bar showing how much of the current day has passed.
        int width = mc.font.width(line);
        graphics.fill(4, 14, 4 + width, 15, 0x60000000);
        graphics.fill(4, 14, 4 + Math.round(width * ClientState.dayProgress), 15, 0xC07FD8FF);
    }
}
