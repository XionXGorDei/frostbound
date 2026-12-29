package dev.frostbound.escalation.heating;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

import net.minecraft.core.BlockPos;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.block.Block;

/**
 * Blocks of the thaw reactor (furnace III): a 5x5 base, a 3x3 tower in its middle, the controller in the middle of the
 * front edge of the base.
 * <pre>
 *   y 0    reactor plate 5x5, the CONTROLLER in the middle of the front edge
 *   y 1    3x3: the core in the middle; front and corners casing, west energy port, east nitrogen port, back heat outlet
 *   y 2,3  3x3 ring of cryo glass (the middle stays empty: the glow of the core)
 *   y 4    3x3 ring of superconducting coils
 *   y 5    3x3 casing
 * </pre>
 */
public enum ReactorKind implements StringRepresentable, Multiblock.Kind {
    PLATE("plate", () -> Heating.REACTOR_PLATE.get()),
    CASING("casing", () -> Heating.REACTOR_CASING.get()),
    GLASS("glass", () -> Heating.CRYO_GLASS.get()),
    COIL("coil", () -> Heating.COIL.get()),
    CORE("core", () -> Heating.REACTOR_CORE.get()),
    ENERGY("energy", () -> Heating.ENERGY_PORT.get()),
    NITROGEN("nitrogen", () -> Heating.NITROGEN_PORT.get()),
    OUTLET("outlet", () -> Heating.HEAT_OUTLET.get());

    private final String name;
    private final Supplier<Block> block;

    ReactorKind(String name, Supplier<Block> block) {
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

    static List<Multiblock.Entry<ReactorKind>> pattern() {
        List<Multiblock.Entry<ReactorKind>> list = new ArrayList<>();
        for (int x = -2; x <= 2; x++) {
            for (int z = 0; z <= 4; z++) {
                if (!(x == 0 && z == 0)) list.add(new Multiblock.Entry<>(new BlockPos(x, 0, z), PLATE));
            }
        }
        for (int x = -1; x <= 1; x++) {
            for (int z = 1; z <= 3; z++) {
                boolean middle = x == 0 && z == 2;
                ReactorKind ring1 = middle ? CORE : x == -1 && z == 2 ? ENERGY : x == 1 && z == 2 ? NITROGEN
                        : x == 0 && z == 3 ? OUTLET : CASING;
                list.add(new Multiblock.Entry<>(new BlockPos(x, 1, z), ring1));
                if (!middle) {
                    list.add(new Multiblock.Entry<>(new BlockPos(x, 2, z), GLASS));
                    list.add(new Multiblock.Entry<>(new BlockPos(x, 3, z), GLASS));
                    list.add(new Multiblock.Entry<>(new BlockPos(x, 4, z), COIL));
                }
                list.add(new Multiblock.Entry<>(new BlockPos(x, 5, z), CASING));
            }
        }
        return list;
    }
}
