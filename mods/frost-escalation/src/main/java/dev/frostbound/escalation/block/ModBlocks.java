package dev.frostbound.escalation.block;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredRegister;

/** Old-world blocks found in ruins. Textures: tools/settlement_art.py. */
public final class ModBlocks {
    public static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(FrostEscalation.MODID);

    /** Rust-eaten machine plating, the building material of the ruins. Drops itself. */
    public static final DeferredBlock<Block> RUSTY_CASING = BLOCKS.registerSimpleBlock("rusty_casing",
            BlockBehaviour.Properties.of().mapColor(MapColor.TERRACOTTA_ORANGE).strength(3f, 6f)
                    .sound(SoundType.METAL).requiresCorrectToolForDrops());
    // Salvage: 4 s by hand for a coin flip of scrap, 1.5 s with a crowbar for the full yield (loot tables decide).
    public static final DeferredBlock<Block> BROKEN_PLATING = BLOCKS.registerSimpleBlock("broken_plating",
            salvage(MapColor.TERRACOTTA_ORANGE));
    public static final DeferredBlock<Block> PIPE_DEBRIS = BLOCKS.registerSimpleBlock("pipe_debris",
            salvage(MapColor.ICE));
    public static final DeferredBlock<DeadMachineBlock> DEAD_MACHINE = BLOCKS.registerBlock("dead_machine",
            DeadMachineBlock::new, salvage(MapColor.TERRACOTTA_ORANGE));
    /** Locked until pried open with a crowbar; loot table set by the ruin. */
    public static final DeferredBlock<RuinSafeBlock> RUIN_SAFE = BLOCKS.registerBlock("ruin_safe",
            RuinSafeBlock::new, BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_GRAY).strength(5f, 1200f)
                    .sound(SoundType.METAL).requiresCorrectToolForDrops());

    private ModBlocks() {}

    /** Hardness 8/3: 80 ticks by hand, 30 with the crowbar's 8/3 speed. */
    private static BlockBehaviour.Properties salvage(MapColor color) {
        return BlockBehaviour.Properties.of().mapColor(color).strength(8f / 3f, 6f).sound(SoundType.METAL);
    }
}
