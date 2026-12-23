package dev.frostbound.escalation;

import net.minecraft.core.registries.Registries;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.levelgen.structure.Structure;

public final class ModTags {
    /** Wreckage that a crowbar takes apart quickly and for full yield. */
    public static final TagKey<Block> SALVAGE = TagKey.create(Registries.BLOCK, FrostEscalation.id("salvage"));
    public static final TagKey<Item> CROWBARS = TagKey.create(Registries.ITEM, FrostEscalation.id("crowbars"));
    /** Every old-world ruin. */
    public static final TagKey<Structure> RUINS = TagKey.create(Registries.STRUCTURE, FrostEscalation.id("ruins"));

    private ModTags() {}
}
