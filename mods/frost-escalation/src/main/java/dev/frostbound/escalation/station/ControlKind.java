package dev.frostbound.escalation.station;

import java.util.List;
import java.util.function.Supplier;

import dev.frostbound.escalation.heating.Multiblock;
import net.minecraft.core.BlockPos;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.block.Block;

/**
 * Blocks of the base control panel, a wall 3 wide and 2 high: the console (HEART) in the middle of the desk, desk
 * blocks on both sides of it, three screens above.
 */
public enum ControlKind implements StringRepresentable, Multiblock.Kind {
    DESK("desk", () -> Stations.PANEL_DESK.get()),
    SCREEN("screen", () -> Stations.PANEL_SCREEN.get());

    private final String name;
    private final Supplier<Block> block;

    ControlKind(String name, Supplier<Block> block) {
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

    static List<Multiblock.Entry<ControlKind>> pattern() {
        return List.of(new Multiblock.Entry<>(new BlockPos(-1, 0, 0), DESK), new Multiblock.Entry<>(new BlockPos(1, 0, 0), DESK),
                new Multiblock.Entry<>(new BlockPos(-1, 1, 0), SCREEN), new Multiblock.Entry<>(new BlockPos(0, 1, 0), SCREEN),
                new Multiblock.Entry<>(new BlockPos(1, 1, 0), SCREEN));
    }
}
