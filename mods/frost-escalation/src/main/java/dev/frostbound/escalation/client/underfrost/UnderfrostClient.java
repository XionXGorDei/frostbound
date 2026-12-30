package dev.frostbound.escalation.client.underfrost;

import dev.frostbound.escalation.client.underfrost.proto.ProtoRenderers;
import dev.frostbound.escalation.client.underfrost.proto.RecolorTextures;
import org.joml.Vector3f;

import com.mojang.blaze3d.shaders.FogShape;
import com.mojang.blaze3d.systems.RenderSystem;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.underfrost.UnderfrostBlocks;
import dev.frostbound.escalation.underfrost.UnderfrostEntities;
import dev.frostbound.escalation.underfrost.UnderfrostFluids;
import dev.frostbound.escalation.underfrost.UnderfrostItems;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.FogRenderer;
import net.minecraft.client.renderer.entity.ThrownItemRenderer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import net.minecraft.world.level.block.Block;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.event.RegisterClientReloadListenersEvent;
import net.neoforged.neoforge.client.event.RegisterColorHandlersEvent;
import net.neoforged.neoforge.client.event.RegisterDimensionSpecialEffectsEvent;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.extensions.common.IClientFluidTypeExtensions;
import net.neoforged.neoforge.client.extensions.common.RegisterClientExtensionsEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;
import net.neoforged.neoforge.common.NeoForge;

/** Client side of the Underfrost: sky, fog, portal overlay, mob renderers, block tints, nitrogen look. */
public final class UnderfrostClient {
    /** Multipliers for the vanilla textures the block models are built on (see tools/underfrost_datagen.py). */
    public static final int PERMAFROST_TINT = 0xBFCDE3;
    public static final int FROST_SLATE_TINT = 0xB4C6E2;
    public static final int RELIC_ICE_TINT = 0x7D8CB8;
    public static final int CRYSTAL_TINT = 0x9EC6FF;
    public static final int ICE_CHARGE_TINT = 0x8ED2FF;

    private UnderfrostClient() {}

    public static void init(IEventBus modBus) {
        modBus.addListener(UnderfrostClient::registerEffects);
        modBus.addListener(UnderfrostClient::registerRenderers);
        modBus.addListener(UnderfrostClient::registerBlockColors);
        modBus.addListener(UnderfrostClient::registerItemColors);
        modBus.addListener(UnderfrostClient::registerExtensions);
        modBus.addListener(UnderfrostClient::registerLayers);
        modBus.addListener(ProtoRenderers::register);
        modBus.addListener((RegisterClientReloadListenersEvent e) -> e.registerReloadListener((ResourceManagerReloadListener) RecolorTextures::reload));
        NeoForge.EVENT_BUS.addListener(PortalOverlay::onClientTick);
        NeoForge.EVENT_BUS.addListener(UnderfrostFog::onClientTick);
        NeoForge.EVENT_BUS.addListener(UnderfrostFog::onRenderFog);
    }

    private static void registerEffects(RegisterDimensionSpecialEffectsEvent event) {
        event.register(FrostEscalation.id("underfrost"), new UnderfrostSky());
    }

    private static void registerRenderers(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(UnderfrostEntities.FROST_SKELETON.get(), FrostSkeletonRenderer::new);
        event.registerEntityRenderer(UnderfrostEntities.FROST_WRAITH.get(), FrostWraithRenderer::new);
        event.registerEntityRenderer(UnderfrostEntities.ICE_CHARGE.get(), ctx -> new ThrownItemRenderer<>(ctx, 1.6f, true));
    }

    private static void registerLayers(RegisterGuiLayersEvent event) {
        event.registerAbove(VanillaGuiLayers.CAMERA_OVERLAYS, FrostEscalation.id("underfrost_portal"), PortalOverlay::render);
    }

    private static void registerBlockColors(RegisterColorHandlersEvent.Block event) {
        tint(event, PERMAFROST_TINT, UnderfrostBlocks.PERMAFROST.get(), UnderfrostBlocks.CRYO_QUARTZ_ORE.get(), UnderfrostBlocks.CRYO_GEYSER.get());
        tint(event, FROST_SLATE_TINT, UnderfrostBlocks.FROST_SLATE.get());
        tint(event, RELIC_ICE_TINT, UnderfrostBlocks.RELIC_ICE.get());
        tint(event, CRYSTAL_TINT, UnderfrostBlocks.FROST_CRYSTAL.get(), UnderfrostBlocks.FROST_CRYSTAL_CLUSTER.get());
    }

    private static void tint(RegisterColorHandlersEvent.Block event, int color, Block... blocks) {
        event.register((state, level, pos, tintIndex) -> tintIndex == 0 ? color : -1, blocks);
    }

    private static void registerItemColors(RegisterColorHandlersEvent.Item event) {
        itemTint(event, PERMAFROST_TINT, UnderfrostBlocks.PERMAFROST.get(), UnderfrostBlocks.CRYO_QUARTZ_ORE.get(), UnderfrostBlocks.CRYO_GEYSER.get());
        itemTint(event, FROST_SLATE_TINT, UnderfrostBlocks.FROST_SLATE.get());
        itemTint(event, RELIC_ICE_TINT, UnderfrostBlocks.RELIC_ICE.get());
        itemTint(event, CRYSTAL_TINT, UnderfrostBlocks.FROST_CRYSTAL.get(), UnderfrostBlocks.FROST_CRYSTAL_CLUSTER.get());
        event.register((stack, tintIndex) -> tintIndex == 0 ? 0xFF000000 | ICE_CHARGE_TINT : -1, UnderfrostItems.ICE_CHARGE.get());
    }

    private static void itemTint(RegisterColorHandlersEvent.Item event, int color, Block... blocks) {
        event.register((stack, tintIndex) -> tintIndex == 0 ? 0xFF000000 | color : -1, blocks);
    }

    private static void registerExtensions(RegisterClientExtensionsEvent event) {
        event.registerFluidType(new IClientFluidTypeExtensions() {
            private static final ResourceLocation STILL = ResourceLocation.withDefaultNamespace("block/water_still");
            private static final ResourceLocation FLOW = ResourceLocation.withDefaultNamespace("block/water_flow");
            private static final ResourceLocation OVERLAY = ResourceLocation.withDefaultNamespace("block/water_overlay");
            private static final ResourceLocation UNDER = ResourceLocation.withDefaultNamespace("textures/misc/underwater.png");

            @Override
            public ResourceLocation getStillTexture() {
                return STILL;
            }

            @Override
            public ResourceLocation getFlowingTexture() {
                return FLOW;
            }

            @Override
            public ResourceLocation getOverlayTexture() {
                return OVERLAY;
            }

            @Override
            public ResourceLocation getRenderOverlayTexture(Minecraft mc) {
                return UNDER;
            }

            @Override
            public int getTintColor() {
                return 0xE08CEEFF;
            }

            @Override
            public Vector3f modifyFogColor(Camera camera, float partialTick, ClientLevel level, int renderDistance, float darkenWorldAmount, Vector3f fluidFogColor) {
                return new Vector3f(0.55f, 0.86f, 0.96f);
            }

            @Override
            public void modifyFogRender(Camera camera, FogRenderer.FogMode mode, float renderDistance, float partialTick, float nearDistance, float farDistance, FogShape shape) {
                RenderSystem.setShaderFogStart(-1f);
                RenderSystem.setShaderFogEnd(4.5f);
            }
        }, UnderfrostFluids.NITROGEN_TYPE.get());
    }
}
