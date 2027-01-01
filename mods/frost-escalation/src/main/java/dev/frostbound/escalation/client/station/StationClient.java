package dev.frostbound.escalation.client.station;

import dev.frostbound.escalation.station.Stations;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.event.ModelEvent;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;

/** Client wiring of the station machines: renderers, models of the formed machines, windows. */
public final class StationClient {
    private StationClient() {}

    public static void init(IEventBus modBus) {
        modBus.addListener(StationClient::renderers);
        modBus.addListener(StationClient::models);
        modBus.addListener(StationClient::screens);
    }

    private static void renderers(EntityRenderersEvent.RegisterRenderers event) {
        event.registerBlockEntityRenderer(Stations.MELTER_BE.get(), ctx -> new SnowMelterRenderer());
        event.registerBlockEntityRenderer(Stations.WEATHER_BE.get(), ctx -> new WeatherStationRenderer());
        event.registerBlockEntityRenderer(Stations.RADIO_BE.get(), ctx -> new RadioRenderer());
        event.registerBlockEntityRenderer(Stations.PANEL_BE.get(), ctx -> new ControlPanelRenderer());
    }

    private static void models(ModelEvent.RegisterAdditional event) {
        StationRenderer.models("snow_melter").forEach(event::register);
        StationRenderer.models("weather_station").forEach(event::register);
        WeatherStationRenderer.parts().forEach(event::register);
        StationRenderer.models("radio_station").forEach(event::register);
        StationRenderer.models("control_panel").forEach(event::register);
    }

    private static void screens(RegisterMenuScreensEvent event) {
        event.register(Stations.MELTER_MENU.get(), SnowMelterScreen::new);
        event.register(Stations.WEATHER_MENU.get(), WeatherScreen::new);
        event.register(Stations.RADIO_MENU.get(), RadioScreen::new);
        event.register(Stations.PANEL_MENU.get(), ControlPanelScreen::new);
    }
}
