package dev.frostbound.escalation.heating;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

import javax.annotation.Nullable;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.EnumProperty;

/**
 * The shape of a multiblock machine built around a heart block: a list of (local position, kind of block). Local
 * coordinates face north (the heart's front looks north): +x east, +y up, +z towards the back; the heart is (0, 0, 0).
 * Formed, every listed block becomes the machine's invisible part block remembering its kind; the heart gets
 * {@code formed=true} and its block entity renderer draws the machine.
 */
public final class Multiblock<K extends Enum<K> & StringRepresentable & Multiblock.Kind> {
    /** A block of the pattern; {@link #block()} is the loose block that is built and given back. */
    public interface Kind {
        Block block();

        /** The block stays itself when the machine forms (drawn by its own model, like the sections of a radio mast). */
        default boolean keepsBlock() {
            return false;
        }
    }

    public record Entry<K>(BlockPos local, K kind) {}

    public record Problem(BlockPos pos, Block wanted) {}

    /** Parts are being written or reverted: their onRemove must not start another disassembly. Shared by all machines. */
    private static boolean busy;

    private final List<Entry<K>> entries;
    private final Supplier<? extends MachineHeartBlock> heart;
    private final Supplier<? extends Block> part;
    private final EnumProperty<K> kindProperty;
    private final BlockPos centre;
    private final int minY, maxY, horizontal;

    public Multiblock(List<Entry<K>> entries, BlockPos centre, Supplier<? extends MachineHeartBlock> heart,
                      Supplier<? extends Block> part, EnumProperty<K> kindProperty) {
        this.entries = List.copyOf(entries);
        this.centre = centre;
        this.heart = heart;
        this.part = part;
        this.kindProperty = kindProperty;
        int lo = 0, hi = 0, h = 0;
        for (Entry<K> e : entries) {
            lo = Math.min(lo, e.local().getY());
            hi = Math.max(hi, e.local().getY());
            h = Math.max(h, Math.max(Math.abs(e.local().getX()), Math.abs(e.local().getZ())));
        }
        minY = lo;
        maxY = hi;
        horizontal = h;
    }

    public List<Entry<K>> entries() {
        return entries;
    }

    public static Rotation rotation(Direction facing) {
        return switch (facing) {
            case EAST -> Rotation.CLOCKWISE_90;
            case SOUTH -> Rotation.CLOCKWISE_180;
            case WEST -> Rotation.COUNTERCLOCKWISE_90;
            default -> Rotation.NONE;
        };
    }

    public static BlockPos toWorld(BlockPos heart, Direction facing, BlockPos local) {
        return heart.offset(local.rotate(rotation(facing)));
    }

    public BlockPos centre(BlockPos heartPos, Direction facing) {
        return toWorld(heartPos, facing, centre);
    }

    /** World positions of the blocks of one kind. */
    public List<BlockPos> positionsOf(BlockPos heartPos, Direction facing, K kind) {
        List<BlockPos> list = new ArrayList<>();
        for (Entry<K> e : entries) if (e.kind() == kind) list.add(toWorld(heartPos, facing, e.local()));
        return list;
    }

    /** All positions of the formed machine, the heart included. */
    public List<BlockPos> positions(BlockPos heartPos, Direction facing) {
        List<BlockPos> list = new ArrayList<>(entries.size() + 1);
        list.add(heartPos);
        for (Entry<K> e : entries) list.add(toWorld(heartPos, facing, e.local()));
        return list;
    }

    public List<Problem> check(Level level, BlockPos heartPos, Direction facing) {
        List<Problem> problems = new ArrayList<>();
        for (Entry<K> e : entries) {
            BlockPos pos = toWorld(heartPos, facing, e.local());
            if (!level.getBlockState(pos).is(e.kind().block())) problems.add(new Problem(pos, e.kind().block()));
        }
        return problems;
    }

    public void form(Level level, BlockPos heartPos, Direction facing) {
        busy = true;
        try {
            for (Entry<K> e : entries) {
                if (e.kind().keepsBlock()) continue;
                BlockPos pos = toWorld(heartPos, facing, e.local());
                level.setBlock(pos, part.get().defaultBlockState().setValue(kindProperty, e.kind()), Block.UPDATE_ALL);
            }
            BlockState state = level.getBlockState(heartPos);
            if (state.is(heart.get())) level.setBlock(heartPos, state.setValue(MachineHeartBlock.FORMED, true), Block.UPDATE_ALL);
        } finally {
            busy = false;
        }
    }

    /** Turns every part back into its block and the heart into an unformed heart; {@code removed} is left alone. */
    public void unform(Level level, BlockPos heartPos, Direction facing, @Nullable BlockPos removed) {
        if (busy) return;
        busy = true;
        try {
            for (Entry<K> e : entries) {
                if (e.kind().keepsBlock()) continue;
                BlockPos pos = toWorld(heartPos, facing, e.local());
                if (pos.equals(removed)) continue;
                BlockState state = level.getBlockState(pos);
                if (state.is(part.get())) level.setBlock(pos, state.getValue(kindProperty).block().defaultBlockState(), Block.UPDATE_ALL);
            }
            BlockState state = level.getBlockState(heartPos);
            if (!heartPos.equals(removed) && state.is(heart.get()) && state.getValue(MachineHeartBlock.FORMED)) {
                level.setBlock(heartPos, state.setValue(MachineHeartBlock.FORMED, false).setValue(MachineHeartBlock.LIT, false),
                        Block.UPDATE_ALL);
            }
        } finally {
            busy = false;
        }
    }

    public static boolean busy() {
        return busy;
    }

    /** The formed heart a part belongs to: every heart position the part could have is looked at. */
    @Nullable
    public BlockPos findHeart(Level level, BlockPos partPos) {
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        for (int dy = -maxY; dy <= -minY; dy++) {
            for (int dx = -horizontal; dx <= horizontal; dx++) {
                for (int dz = -horizontal; dz <= horizontal; dz++) {
                    cursor.set(partPos.getX() + dx, partPos.getY() + dy, partPos.getZ() + dz);
                    BlockState state = level.getBlockState(cursor);
                    if (!state.is(heart.get()) || !state.getValue(MachineHeartBlock.FORMED)) continue;
                    Direction facing = state.getValue(MachineHeartBlock.FACING);
                    for (Entry<K> e : entries) {
                        if (toWorld(cursor, facing, e.local()).equals(partPos)) return cursor.immutable();
                    }
                }
            }
        }
        return null;
    }
}
