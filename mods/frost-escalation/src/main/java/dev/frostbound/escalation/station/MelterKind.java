package dev.frostbound.escalation.station;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

import dev.frostbound.escalation.furnace.Furnaces;
import dev.frostbound.escalation.heating.Multiblock;
import net.minecraft.core.BlockPos;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.block.Block;

/**
 * Blocks of the snow melter, 3x3x3, the heart in the middle of the front of the firebox:
 * <pre>
 *   y 0   firebrick, the furnace grate in the middle, the HEART in the middle of the front row
 *   y 1   melter tank everywhere (the copper vat)
 *   y 2   snow hopper everywhere (the bowl on top)
 * </pre>
 */
public enum MelterKind implements StringRepresentable, Multiblock.Kind {
    FIREBRICK("firebrick", () -> Furnaces.FIREBRICK.get()),
    GRATE("grate", () -> Furnaces.GRATE.get()),
    TANK("tank", () -> Stations.MELTER_TANK.get()),
    HOPPER("hopper", () -> Stations.MELTER_HOPPER.get());

    private final String name;
    private final Supplier<Block> block;

    MelterKind(String name, Supplier<Block> block) {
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

    static List<Multiblock.Entry<MelterKind>> pattern() {
        List<Multiblock.Entry<MelterKind>> list = new ArrayList<>();
        for (int x = -1; x <= 1; x++) {
            for (int z = 0; z <= 2; z++) {
                if (!(x == 0 && z == 0)) list.add(new Multiblock.Entry<>(new BlockPos(x, 0, z), x == 0 && z == 1 ? GRATE : FIREBRICK));
                list.add(new Multiblock.Entry<>(new BlockPos(x, 1, z), TANK));
                list.add(new Multiblock.Entry<>(new BlockPos(x, 2, z), HOPPER));
            }
        }
        return list;
    }
}
