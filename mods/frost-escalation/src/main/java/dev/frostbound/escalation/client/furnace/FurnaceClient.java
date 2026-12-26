package dev.frostbound.escalation.client.furnace;

import dev.frostbound.escalation.furnace.Furnaces;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.event.ModelEvent;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;
import net.neoforged.neoforge.common.NeoForge;

/** Client wiring of the settlement furnace: the machine renderer, its models, the window and the ghosts. */
public final class FurnaceClient {
    private FurnaceClient() {}

    public static void init(IEventBus modBus) {
        modBus.addListener(FurnaceClient::renderers);
        modBus.addListener(FurnaceClient::models);
        modBus.addListener(FurnaceClient::screens);
        NeoForge.EVENT_BUS.addListener(GhostBlocks::render);
        NeoForge.EVENT_BUS.addListener((ClientPlayerNetworkEvent.LoggingOut e) -> GhostBlocks.clear());
    }

    private static void renderers(EntityRenderersEvent.RegisterRenderers event) {
        event.registerBlockEntityRenderer(Furnaces.FURNACE.get(), SettlementFurnaceRenderer::new);
    }

    private static void models(ModelEvent.RegisterAdditional event) {
        SettlementFurnaceRenderer.MODELS.forEach(event::register);
    }

    private static void screens(RegisterMenuScreensEvent event) {
        event.register(Furnaces.MENU.get(), SettlementFurnaceScreen::new);
    }
}
