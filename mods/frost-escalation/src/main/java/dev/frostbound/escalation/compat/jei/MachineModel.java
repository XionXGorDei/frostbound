package dev.frostbound.escalation.compat.jei;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeSet;
import java.util.concurrent.ConcurrentHashMap;

import dev.frostbound.escalation.heating.MultiblockGuide;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/**
 * A machine of {@link MultiblockGuide} made ready for the page: its blocks with the heart, its layers from the bottom up,
 * the blocks to build it from with counts per layer, and where everything sits in the recipe area.
 */
final class MachineModel {
    /** A block of the machine; {@code layer} counts from 1 at the bottom. */
    record Placed(int x, int y, int z, BlockState state, int layer, boolean heart) {}

    /** A block to build from: the stack of all of it, and how many go into each layer (index 0 = layer 1). */
    record Material(Block block, ItemStack stack, int[] perLayer) {}

    static final int WIDTH = 180;
    /** Fits the JEI window on a screen 240 GUI pixels high (auto GUI scale on 1440p and 4K). */
    static final int HEIGHT = 144;
    /** Top of the body under the two header lines. */
    static final int BODY_Y = 21;
    static final int COLUMN_W = 20;
    static final int COLUMN_X = WIDTH - COLUMN_W;
    private static final int SLOT_ROWS = 5;

    private static final Map<ResourceLocation, MachineModel> CACHE = new ConcurrentHashMap<>();

    final MultiblockGuide.Machine machine;
    /** Bottom up, front to back, west to east. */
    final List<Placed> blocks;
    /** The y of each layer, bottom up. */
    final int[] layerY;
    final List<Material> materials;
    final int minY, maxY;
    /** Middle of the footprint, and the distance from it to a corner of the footprint. */
    final float centreX, centreZ, radius;
    /** Columns of material slots left of the view, and the view itself. */
    final int columns, viewX, viewY, viewW, viewH;

    static MachineModel of(MultiblockGuide.Machine machine) {
        return CACHE.computeIfAbsent(machine.id(), id -> new MachineModel(machine));
    }

    private MachineModel(MultiblockGuide.Machine machine) {
        this.machine = machine;
        List<MultiblockGuide.Part> parts = new ArrayList<>(machine.parts().get());
        Block heart = machine.heart().get();
        parts.add(new MultiblockGuide.Part(BlockPos.ZERO, heart));
        parts.sort(Comparator.comparingInt((MultiblockGuide.Part p) -> p.local().getY())
                .thenComparingInt(p -> p.local().getZ()).thenComparingInt(p -> p.local().getX()));

        TreeSet<Integer> ys = new TreeSet<>();
        int x0 = Integer.MAX_VALUE, x1 = Integer.MIN_VALUE, z0 = Integer.MAX_VALUE, z1 = Integer.MIN_VALUE;
        for (MultiblockGuide.Part p : parts) {
            ys.add(p.local().getY());
            x0 = Math.min(x0, p.local().getX());
            x1 = Math.max(x1, p.local().getX());
            z0 = Math.min(z0, p.local().getZ());
            z1 = Math.max(z1, p.local().getZ());
        }
        layerY = ys.stream().mapToInt(Integer::intValue).toArray();
        minY = layerY[0];
        maxY = layerY[layerY.length - 1];
        centreX = (x0 + x1 + 1) / 2f;
        centreZ = (z0 + z1 + 1) / 2f;
        float halfX = (x1 - x0 + 1) / 2f, halfZ = (z1 - z0 + 1) / 2f;
        radius = (float) Math.sqrt(halfX * halfX + halfZ * halfZ);

        List<Placed> placed = new ArrayList<>(parts.size());
        Map<Block, int[]> counts = new LinkedHashMap<>();
        for (MultiblockGuide.Part p : parts) {
            int layer = ys.headSet(p.local().getY()).size() + 1;
            boolean isHeart = p.block() == heart && p.local().equals(BlockPos.ZERO);
            placed.add(new Placed(p.local().getX(), p.local().getY(), p.local().getZ(), p.block().defaultBlockState(), layer, isHeart));
            if (!isHeart) counts.computeIfAbsent(p.block(), b -> new int[layerY.length])[layer - 1]++;
        }
        blocks = List.copyOf(placed);
        List<Material> list = new ArrayList<>();
        counts.forEach((block, perLayer) -> {
            int total = 0;
            for (int n : perLayer) total += n;
            ItemStack stack = new ItemStack(block.asItem(), total);
            if (!stack.is(Items.AIR)) list.add(new Material(block, stack, perLayer));
        });
        materials = List.copyOf(list);

        columns = Math.max(2, (materials.size() + SLOT_ROWS - 1) / SLOT_ROWS);
        viewX = columns * 18 + 3;
        viewY = BODY_Y;
        viewW = COLUMN_X - 2 - viewX;
        viewH = HEIGHT - BODY_Y;
    }

    int layers() {
        return layerY.length;
    }

    /** The heart's slot: the big output slot on top of the material columns. */
    int heartSlotX() {
        return columns * 9 - 8;
    }

    int heartSlotY() {
        return BODY_Y + 5;
    }

    int slotX(int i) {
        return 1 + (i % columns) * 18;
    }

    int slotY(int i) {
        return BODY_Y + 31 + (i / columns) * 18;
    }
}
