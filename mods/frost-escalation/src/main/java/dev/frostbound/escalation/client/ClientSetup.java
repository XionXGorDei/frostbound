package dev.frostbound.escalation.client;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.world.Epoch;
import net.minecraft.ChatFormatting;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.util.Mth;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.material.FogType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.event.ViewportEvent;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.client.gui.ConfigurationScreen;
import net.neoforged.neoforge.client.gui.IConfigScreenFactory;
import net.neoforged.neoforge.common.ModConfigSpec;

/** Client-only wiring: HUD layer, blizzard fog and client config. Only loaded on the physical client. */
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
        NeoForge.EVENT_BUS.addListener(ClientSetup::onClientTick);
        NeoForge.EVENT_BUS.addListener(ClientSetup::onRenderFog);
        NeoForge.EVENT_BUS.addListener(ClientSetup::onFogColor);
    }

    /** 0..1, eased towards 1 while a blizzard is active and the player is outdoors in the overworld. */
    private static float blizzardFog;
    private static float blizzardFogPrev;

    private static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        blizzardFogPrev = blizzardFog;
        boolean exposed = ClientState.blizzard && mc.level != null && mc.player != null
                && mc.level.dimension() == Level.OVERWORLD
                && mc.level.canSeeSky(BlockPos.containing(mc.player.getEyePosition()));
        float target = exposed ? 1f : 0f;
        blizzardFog += Mth.clamp(target - blizzardFog, -0.02f, 0.02f);
    }

    private static float fog(double partialTick) {
        return Mth.lerp((float) partialTick, blizzardFogPrev, blizzardFog);
    }

    private static void onRenderFog(ViewportEvent.RenderFog event) {
        float f = fog(event.getPartialTick());
        if (f <= 0 || event.getType() != FogType.NONE) return;
        event.setNearPlaneDistance(Mth.lerp(f, event.getNearPlaneDistance(), 0f));
        event.setFarPlaneDistance(Mth.lerp(f, event.getFarPlaneDistance(), 22f));
        event.setCanceled(true);
    }

    private static void onFogColor(ViewportEvent.ComputeFogColor event) {
        float f = fog(event.getPartialTick());
        if (f <= 0) return;
        event.setRed(Mth.lerp(f, event.getRed(), 0.82f));
        event.setGreen(Mth.lerp(f, event.getGreen(), 0.87f));
        event.setBlue(Mth.lerp(f, event.getBlue(), 0.93f));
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
        if (ClientState.blizzard) {
            line = line.copy().append(Component.literal(" · ").withStyle(ChatFormatting.DARK_GRAY))
                    .append(Component.translatable("hud.frostescalation.blizzard").withStyle(ChatFormatting.WHITE, ChatFormatting.BOLD));
        }
        graphics.drawString(mc.font, line, 4, 4, 0xFFFFFF, true);
        // Thin bar showing how much of the current day has passed.
        int width = mc.font.width(line);
        graphics.fill(4, 14, 4 + width, 15, 0x60000000);
        graphics.fill(4, 14, 4 + Math.round(width * ClientState.dayProgress), 15, 0xC07FD8FF);
    }
}
