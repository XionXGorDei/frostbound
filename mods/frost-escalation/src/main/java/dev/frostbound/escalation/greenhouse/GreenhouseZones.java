package dev.frostbound.escalation.greenhouse;

import java.util.HashMap;
import java.util.Map;

import javax.annotation.Nullable;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.furnace.HeatRoom;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.BonemealEvent;
import net.neoforged.neoforge.event.level.LevelEvent;
import net.neoforged.neoforge.event.level.block.CropGrowEvent;

/**
 * The greenhouses of each level: the room of every working climate controller and how fast things grow in it. Crops
 * (block tag frostescalation:greenhouse_crops) grow only inside one: the crop-grow event is decided last, after any
 * other mod (Serene Seasons denies growth out of season; a greenhouse lets it grow anyway). Server thread only.
 */
public final class GreenhouseZones {
    public static final TagKey<Block> CROPS = TagKey.create(Registries.BLOCK, FrostEscalation.id("greenhouse_crops"));
    /** What a tier 1 controller can grow: the plain field crops. */
    public static final TagKey<Block> BASIC = TagKey.create(Registries.BLOCK, FrostEscalation.id("greenhouse_basic"));

    /** One greenhouse: its room, the share of normal growth a crop gets per growth try, and whether it grows only basics. */
    public record Zone(HeatRoom room, double growth, boolean basicOnly) {}

    private static final Map<ResourceKey<Level>, Map<BlockPos, Zone>> ZONES = new HashMap<>();

    private GreenhouseZones() {}

    static void register() {
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, GreenhouseZones::onCropGrow);
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, GreenhouseZones::onBonemeal);
        NeoForge.EVENT_BUS.addListener((LevelEvent.Unload e) -> {
            if (e.getLevel() instanceof Level level) ZONES.remove(level.dimension());
        });
    }

    static void put(Level level, BlockPos controller, Zone zone) {
        if (!zone.room().exists()) {
            remove(level, controller);
            return;
        }
        ZONES.computeIfAbsent(level.dimension(), k -> new HashMap<>()).put(controller.immutable(), zone);
    }

    static void remove(Level level, BlockPos controller) {
        Map<BlockPos, Zone> map = ZONES.get(level.dimension());
        if (map != null) map.remove(controller);
    }

    /** The greenhouse a crop at {@code pos} stands in, the fastest if rooms overlap. */
    @Nullable
    public static Zone at(Level level, BlockPos pos) {
        Map<BlockPos, Zone> map = ZONES.get(level.dimension());
        if (map == null) return null;
        Zone best = null;
        for (Zone z : map.values()) {
            if (z.room().contains(pos) && (best == null || z.growth() > best.growth())) best = z;
        }
        return best;
    }

    /** Share of the normal growth a crop of {@code state} gets at {@code pos}: 0 outside a greenhouse. */
    public static double growth(Level level, BlockPos pos, BlockState state) {
        Zone z = at(level, pos);
        if (z == null) return 0;
        if (z.basicOnly() && !state.is(BASIC)) return 0;
        return z.growth();
    }

    private static void onCropGrow(CropGrowEvent.Pre event) {
        if (!(event.getLevel() instanceof Level level) || level.isClientSide || !GreenhouseConfig.ONLY_IN_GREENHOUSES.get()) return;
        BlockState state = event.getState();
        if (!state.is(CROPS)) return;
        double g = growth(level, event.getPos(), state);
        // inside a greenhouse vanilla's own chance (farmland, neighbours) still applies on top of ours
        event.setResult(g > 0 && level.random.nextDouble() < Math.min(1, g) ? CropGrowEvent.Pre.Result.DEFAULT
                : CropGrowEvent.Pre.Result.DO_NOT_GROW);
    }

    private static void onBonemeal(BonemealEvent event) {
        Level level = event.getLevel();
        if (level.isClientSide || !GreenhouseConfig.ONLY_IN_GREENHOUSES.get() || !event.getState().is(CROPS)) return;
        if (growth(level, event.getPos(), event.getState()) <= 0) event.setCanceled(true);
    }
}
