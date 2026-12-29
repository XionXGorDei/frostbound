package dev.frostbound.escalation.heating;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

import dev.frostbound.escalation.furnace.Furnaces;
import net.minecraft.core.BlockPos;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.block.Block;

/**
 * Blocks of the boiler house (furnace II), 5x3, the heart in the middle of the front of the firebox:
 * <pre>
 *   y 0    firebrick everywhere, the HEART in the middle of the front row
 *   y 1    boiler plate everywhere, a heat outlet at both ends of the middle row (the ends of the drum)
 *   y 2    the middle row: boiler plate (the top of the drum)
 *   y 3-5  flue at x +1 of the middle row
 * </pre>
 */
public enum BoilerKind implements StringRepresentable, Multiblock.Kind {
    FIREBRICK("firebrick", () -> Furnaces.FIREBRICK.get()),
    PLATE("plate", () -> Heating.BOILER_PLATE.get()),
    OUTLET("outlet", () -> Heating.HEAT_OUTLET.get()),
    FLUE("flue", () -> Furnaces.FLUE.get());

    private final String name;
    private final Supplier<Block> block;

    BoilerKind(String name, Supplier<Block> block) {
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

    static List<Multiblock.Entry<BoilerKind>> pattern() {
        List<Multiblock.Entry<BoilerKind>> list = new ArrayList<>();
        for (int x = -2; x <= 2; x++) {
            for (int z = 0; z <= 2; z++) {
                if (!(x == 0 && z == 0)) list.add(new Multiblock.Entry<>(new BlockPos(x, 0, z), FIREBRICK));
                boolean end = z == 1 && Math.abs(x) == 2;
                list.add(new Multiblock.Entry<>(new BlockPos(x, 1, z), end ? OUTLET : PLATE));
            }
            list.add(new Multiblock.Entry<>(new BlockPos(x, 2, 1), PLATE));
        }
        for (int y = 3; y <= 5; y++) list.add(new Multiblock.Entry<>(new BlockPos(1, y, 1), FLUE));
        return list;
    }
}
