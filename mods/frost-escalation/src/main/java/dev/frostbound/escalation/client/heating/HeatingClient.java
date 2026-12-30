package dev.frostbound.escalation.client.heating;

import dev.frostbound.escalation.heating.Heating;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.event.ModelEvent;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;

/** Client wiring of the heating machines: their renderers and models, the windows. */
public final class HeatingClient {
    private HeatingClient() {}

    public static void init(IEventBus modBus) {
        modBus.addListener(HeatingClient::renderers);
        modBus.addListener(HeatingClient::models);
        modBus.addListener(HeatingClient::screens);
    }

    private static void renderers(EntityRenderersEvent.RegisterRenderers event) {
        // offsets and scales: tools/heating_model.py (BOILER_OFFSET / BOILER_SCALE, REACTOR_OFFSET / REACTOR_SCALE)
        event.registerBlockEntityRenderer(Heating.BOILER_BE.get(), ctx -> new MachineRenderer<>("boiler", 40, 48, 24, 3));
        event.registerBlockEntityRenderer(Heating.REACTOR_BE.get(), ctx -> new MachineRenderer<>("reactor", 40, 64, 40, 4));
    }

    private static void models(ModelEvent.RegisterAdditional event) {
        MachineRenderer.models("boiler").forEach(event::register);
        MachineRenderer.models("reactor").forEach(event::register);
    }

    private static void screens(RegisterMenuScreensEvent event) {
        event.register(Heating.BOILER_MENU.get(), BoilerScreen::new);
        event.register(Heating.REACTOR_MENU.get(), ReactorScreen::new);
        event.register(dev.frostbound.escalation.greenhouse.Greenhouses.MENU.get(), ClimateScreen::new);
    }
}
