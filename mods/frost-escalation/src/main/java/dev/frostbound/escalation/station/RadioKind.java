package dev.frostbound.escalation.station;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

import dev.frostbound.escalation.heating.Multiblock;
import dev.frostbound.escalation.heating.MultiblockGuide;
import net.minecraft.core.BlockPos;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Blocks of the radio mast. The radio station (HEART) in front; behind it the mast footing with at least six mast
 * sections on it, then any number more and the antenna on top (the height gives the range); three guy anchors three
 * blocks out to the sides and the back. The sections stay themselves when it forms (their lattice is their own model).
 * <pre>
 *   (0, 0, 1)            footing          (-3, 0, 1) (3, 0, 1) (0, 0, 4)   guy anchors
 *   (0, 1..6, 1)         mast sections    above: more sections, the antenna on top (checked by the station)
 * </pre>
 */
public enum RadioKind implements StringRepresentable, Multiblock.Kind {
    FOOTING("footing", () -> Stations.MAST_FOOTING.get(), false),
    SECTION("section", () -> Stations.MAST_SECTION.get(), true),
    ANCHOR("anchor", () -> Stations.GUY_ANCHOR.get(), false);

    public static final int MIN_SECTIONS = 6;
    private final String name;
    private final Supplier<Block> block;
    private final boolean keeps;

    RadioKind(String name, Supplier<Block> block, boolean keeps) {
        this.name = name;
        this.block = block;
        this.keeps = keeps;
    }

    @Override
    public Block block() {
        return block.get();
    }

    @Override
    public boolean keepsBlock() {
        return keeps;
    }

    @Override
    public String getSerializedName() {
        return name;
    }

    static List<Multiblock.Entry<RadioKind>> pattern() {
        List<Multiblock.Entry<RadioKind>> list = new ArrayList<>();
        list.add(new Multiblock.Entry<>(new BlockPos(0, 0, 1), FOOTING));
        for (int y = 1; y <= MIN_SECTIONS; y++) list.add(new Multiblock.Entry<>(new BlockPos(0, y, 1), SECTION));
        list.add(new Multiblock.Entry<>(new BlockPos(-3, 0, 1), ANCHOR));
        list.add(new Multiblock.Entry<>(new BlockPos(3, 0, 1), ANCHOR));
        list.add(new Multiblock.Entry<>(new BlockPos(0, 0, 4), ANCHOR));
        return list;
    }

    /** The mast as the JEI page draws it: the pattern with the sections in their bands, and the antenna the station checks apart. */
    public static List<MultiblockGuide.Part> guide() {
        List<MultiblockGuide.Part> parts = new ArrayList<>();
        for (Multiblock.Entry<RadioKind> e : pattern()) {
            BlockState state = e.kind().block().defaultBlockState();
            if (e.kind() == SECTION) state = state.setValue(MastSectionBlock.RED, Math.floorMod(e.local().getY(), 2) == 0);
            parts.add(new MultiblockGuide.Part(e.local(), state));
        }
        parts.add(new MultiblockGuide.Part(new BlockPos(0, MIN_SECTIONS + 1, 1), Stations.MAST_ANTENNA.get()));
        return parts;
    }
}
