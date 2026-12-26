package dev.frostbound.escalation.furnace;

import java.util.function.Supplier;

import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.block.Block;

/** The blocks the furnace is built from. A formed part remembers its kind, so it can turn back into that block. */
public enum PartKind implements StringRepresentable {
    FIREBRICK("firebrick", () -> Furnaces.FIREBRICK.get()),
    CASING("casing", () -> Furnaces.CASING.get()),
    GRATE("grate", () -> Furnaces.GRATE.get()),
    FLUE("flue", () -> Furnaces.FLUE.get()),
    HEART("heart", () -> Furnaces.HEART.get());

    private final String name;
    private final Supplier<Block> block;

    PartKind(String name, Supplier<Block> block) {
        this.name = name;
        this.block = block;
    }

    public Block block() {
        return block.get();
    }

    @Override
    public String getSerializedName() {
        return name;
    }
}
