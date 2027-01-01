package dev.frostbound.escalation.station;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

import dev.frostbound.escalation.heating.Multiblock;
import net.minecraft.core.BlockPos;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.block.Block;

/**
 * Blocks of the weather station, 3 wide and 2 deep, the console (HEART) in the middle of the front:
 * <pre>
 *   behind the console   a mast of four weather mast blocks with the anemometer on top
 *   left of the mast     the snow gauge
 *   right of the mast    the instrument shelter (a louvered box on legs)
 * </pre>
 */
public enum WeatherKind implements StringRepresentable, Multiblock.Kind {
    MAST("mast", () -> Stations.WEATHER_MAST.get()),
    ANEMOMETER("anemometer", () -> Stations.ANEMOMETER.get()),
    SHELTER("shelter", () -> Stations.INSTRUMENT_SHELTER.get()),
    GAUGE("gauge", () -> Stations.SNOW_GAUGE.get());

    private final String name;
    private final Supplier<Block> block;

    WeatherKind(String name, Supplier<Block> block) {
        this.name = name;
        this.block = block;
    }

    @Override
    public Block block() {
        return block.get();
    }

    @Override
    public String getSerializedName() {
        return name;
    }

    static List<Multiblock.Entry<WeatherKind>> pattern() {
        List<Multiblock.Entry<WeatherKind>> list = new ArrayList<>();
        for (int y = 0; y < 4; y++) list.add(new Multiblock.Entry<>(new BlockPos(0, y, 1), MAST));
        list.add(new Multiblock.Entry<>(new BlockPos(0, 4, 1), ANEMOMETER));
        list.add(new Multiblock.Entry<>(new BlockPos(1, 0, 1), SHELTER));
        list.add(new Multiblock.Entry<>(new BlockPos(-1, 0, 1), GAUGE));
        return list;
    }
}
