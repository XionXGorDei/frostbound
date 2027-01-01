package dev.frostbound.escalation.heating;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Function;
import java.util.function.Supplier;

import com.google.common.base.Suppliers;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.block.Block;

/**
 * Every multiblock machine of the mod and what it is built from: the JEI page "Multiblocks" (compat.jei) draws each one
 * layer by layer from here. A machine adds itself with one line next to its pattern:
 * <pre>MultiblockGuide.add(BOILER_PATTERN, BOILER_HEART, "boiler", 2);</pre>
 * The id names the lang keys of the page: {@code multiblock.frostescalation.<id>} (the machine) and
 * {@code multiblock.frostescalation.<id>.desc} (one line on what it does). The tier is shown as a Roman numeral, 0 = none.
 * A machine whose tiers are built from different blocks adds one entry per tier. Nothing here needs JEI.
 */
public final class MultiblockGuide {
    /** A block of the machine. Local coordinates as in {@link Multiblock}: the heart is 0 0 0 and its front looks north. */
    public record Part(BlockPos local, Block block) {}

    public record Machine(ResourceLocation id, int tier, Supplier<? extends Block> heart, Supplier<List<Part>> parts) {
        public Component name() {
            return Component.translatable(id.toLanguageKey("multiblock"));
        }

        public Component description() {
            return Component.translatable(id.toLanguageKey("multiblock", "desc"));
        }
    }

    private static final List<Machine> MACHINES = new ArrayList<>();

    private MultiblockGuide() {}

    /** A machine on {@link Multiblock}: its pattern, its heart, the id of its lang keys and its tier. */
    public static void add(Multiblock<?> pattern, Supplier<? extends Block> heart, String id, int tier) {
        add(pattern.entries(), Multiblock.Entry::local, e -> e.kind().block(), heart, id, tier);
    }

    /** A machine with a pattern of its own kind: the entries and how to read the position and the block of one. */
    public static <E> void add(List<E> entries, Function<E, BlockPos> local, Function<E, Block> block,
                               Supplier<? extends Block> heart, String id, int tier) {
        // blocks are looked up on first use: the registries are not filled yet when a machine adds itself
        Supplier<List<Part>> parts = Suppliers.memoize(() -> entries.stream().map(e -> new Part(local.apply(e), block.apply(e))).toList());
        synchronized (MACHINES) {
            MACHINES.add(new Machine(ResourceLocation.fromNamespaceAndPath(FrostEscalation.MODID, id), tier, heart, parts));
        }
    }

    /** The machines in the order they were added. */
    public static List<Machine> machines() {
        synchronized (MACHINES) {
            return List.copyOf(MACHINES);
        }
    }
}
