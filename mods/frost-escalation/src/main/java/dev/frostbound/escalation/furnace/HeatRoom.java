package dev.frostbound.escalation.furnace;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

import it.unimi.dsi.fastutil.longs.Long2ByteOpenHashMap;
import it.unimi.dsi.fastutil.longs.Long2IntOpenHashMap;
import it.unimi.dsi.fastutil.longs.LongArrayFIFOQueue;
import it.unimi.dsi.fastutil.longs.LongOpenHashSet;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * The room a furnace heats: the air around it, found by a flood fill that stops at walls, at outside air, at the reach
 * of the tier and at its most volume. Outside air is air under the open sky that is not walled in: the column of air
 * under a hole in the roof still belongs to the room (walls on all four sides), the hole itself is the opening.
 * Every face on the edge of that air loses heat:
 * <ul>
 * <li>a face into air that is not the room (sky, past the reach, past the volume) is an opening;</li>
 * <li>a face into a leaky block (fence, bars, leaves) is a gap;</li>
 * <li>a face into a wall loses through the wall: up to three blocks add up like resistances, deeper is ground;
 *     a wall with the same room on its other side loses nothing.</li>
 * </ul>
 * Openings and gaps exchange air: they lose more high up than at the floor and more in a blizzard, so they are kept
 * per direction; walls are a single number.
 */
public record HeatRoom(LongOpenHashSet cells, int volume, int faces, double walls, double[] openings, boolean capped,
                       List<Leak> leaks, int[] kinds, int minX, int minY, int minZ, int maxX, int maxY, int maxZ) {
    /** No room: the furnace stands under the open sky (or is walled in solid). */
    public static final HeatRoom NONE = new HeatRoom(new LongOpenHashSet(), 0, 0, 0, new double[6], false, List.of(),
            new int[Insulation.Kind.values().length], 0, 0, 0, 0, 0, 0);
    /** Most leaks kept for the particles. */
    public static final int MAX_LEAKS = 48;

    /** One face that lets much heat out: the cell of the room, the direction out of it, its class and loss. */
    public record Leak(long cell, Direction dir, Insulation.Kind kind, float u) {}

    public boolean exists() {
        return volume > 0;
    }

    /** Total heat loss per degree with the given multipliers for openings facing each direction. */
    public double ua(double[] openingFactors) {
        double sum = walls;
        for (int d = 0; d < 6; d++) sum += openings[d] * openingFactors[d];
        return sum;
    }

    public double capacity() {
        return FurnaceConfig.AIR_CAPACITY.get() * volume + FurnaceConfig.WALL_CAPACITY.get() * faces;
    }

    public boolean contains(BlockPos pos) {
        return pos.getX() >= minX && pos.getX() <= maxX && pos.getY() >= minY && pos.getY() <= maxY
                && pos.getZ() >= minZ && pos.getZ() <= maxZ && cells.contains(pos.asLong());
    }

    public int leakCount() {
        return kinds[Insulation.Kind.OPEN.ordinal()] + kinds[Insulation.Kind.LEAKY.ordinal()]
                + kinds[Insulation.Kind.THIN.ordinal()] + kinds[Insulation.Kind.POOR.ordinal()];
    }

    /** Looks at the room around a formed furnace. Runs on the server thread; reads only loaded chunks. */
    public static HeatRoom scan(Level level, BlockPos heart, Direction facing, int maxVolume, int reach) {
        // the flue goes up through the roof, its sides are outside: seeds only around the lower three layers
        return scan(level, FurnacePattern.positions(heart, facing), heart.getY() + 1, FurnacePattern.centre(heart, facing),
                maxVolume, reach);
    }

    /**
     * Looks at the room around any heat giver: {@code structure} is solid and part of no wall, the air next to its
     * blocks up to {@code seedMaxY} starts the flood fill, {@code reach} is measured from {@code centre}.
     */
    public static HeatRoom scan(Level level, List<BlockPos> structure, int seedMaxY, BlockPos centre, int maxVolume, int reach) {
        LongOpenHashSet solid = new LongOpenHashSet();
        for (BlockPos p : structure) solid.add(p.asLong());
        Sky sky = new Sky(level, Math.min(reach, 24));
        double reach2 = (double) reach * reach;

        LongOpenHashSet cells = new LongOpenHashSet();
        LongArrayFIFOQueue queue = new LongArrayFIFOQueue();
        BlockPos.MutableBlockPos n = new BlockPos.MutableBlockPos();
        for (BlockPos p : structure) {
            if (p.getY() > seedMaxY) continue;
            for (Direction d : Direction.values()) {
                n.setWithOffset(p, d);
                long key = n.asLong();
                if (solid.contains(key) || cells.contains(key) || !level.isLoaded(n)) continue;
                if (Insulation.blocks(level, n, level.getBlockState(n), d) || sky.outside(n)) continue;
                cells.add(key);
                queue.enqueue(key);
            }
        }
        boolean capped = false;
        BlockPos.MutableBlockPos c = new BlockPos.MutableBlockPos();
        while (!queue.isEmpty()) {
            c.set(queue.dequeueLong());
            for (Direction d : Direction.values()) {
                n.setWithOffset(c, d);
                long key = n.asLong();
                if (solid.contains(key) || cells.contains(key) || !level.isLoaded(n)) continue;
                if (Insulation.blocks(level, n, level.getBlockState(n), d) || sky.outside(n)) continue;
                if (n.distToCenterSqr(centre.getX() + 0.5, centre.getY() + 0.5, centre.getZ() + 0.5) > reach2) continue;
                if (cells.size() >= maxVolume) {
                    capped = true;
                    continue;
                }
                cells.add(key);
                queue.enqueue(key);
            }
        }
        if (cells.isEmpty()) return NONE;

        int minX = Integer.MAX_VALUE, minY = Integer.MAX_VALUE, minZ = Integer.MAX_VALUE;
        int maxX = Integer.MIN_VALUE, maxY = Integer.MIN_VALUE, maxZ = Integer.MIN_VALUE;
        for (long key : cells) {
            int x = BlockPos.getX(key), y = BlockPos.getY(key), z = BlockPos.getZ(key);
            minX = Math.min(minX, x); minY = Math.min(minY, y); minZ = Math.min(minZ, z);
            maxX = Math.max(maxX, x); maxY = Math.max(maxY, y); maxZ = Math.max(maxZ, z);
        }

        double uOpen = FurnaceConfig.U_OPEN.get(), uLeaky = FurnaceConfig.U_LEAKY.get();
        double low = FurnaceConfig.STACK_LOW.get(), high = FurnaceConfig.STACK_HIGH.get();
        double deep = FurnaceConfig.U_DEEP_EXTRA.get();
        double walls = 0;
        double[] openings = new double[6];
        int faces = 0;
        int[] kinds = new int[Insulation.Kind.values().length];
        List<Leak> leaks = new ArrayList<>();
        BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
        for (long key : cells) {
            c.set(key);
            double rel = (c.getY() - minY + 0.5) / (maxY - minY + 1.0);
            double stack = low + (high - low) * rel;
            for (Direction d : Direction.values()) {
                n.setWithOffset(c, d);
                long nk = n.asLong();
                if (solid.contains(nk) || cells.contains(nk)) continue;
                BlockState state = level.isLoaded(n) ? level.getBlockState(n) : null;
                if (state == null || !Insulation.blocks(level, n, state, d)) {
                    // air that is not the room: the sky, past the reach or past the volume
                    double u = uOpen * stack;
                    openings[d.ordinal()] += u;
                    faces++;
                    kinds[Insulation.Kind.OPEN.ordinal()]++;
                    leaks.add(new Leak(key, d, Insulation.Kind.OPEN, (float) u));
                    continue;
                }
                Insulation.Kind kind = Insulation.kind(state);
                if (kind == Insulation.Kind.LEAKY) {
                    double u = uLeaky * stack;
                    openings[d.ordinal()] += u;
                    faces++;
                    kinds[kind.ordinal()]++;
                    leaks.add(new Leak(key, d, kind, (float) u));
                    continue;
                }
                // through the wall: add the blocks behind until air (outside or the room) or three deep
                double r = 1.0 / Insulation.u(state);
                double u = -1;
                for (int k = 2; k <= 3 && u < 0; k++) {
                    m.setWithOffset(c, d.getStepX() * k, d.getStepY() * k, d.getStepZ() * k);
                    if (!level.isLoaded(m)) {
                        u = 1.0 / r;
                        break;
                    }
                    BlockState behind = level.getBlockState(m);
                    if (!Insulation.blocks(level, m, behind, d)) {
                        u = cells.contains(m.asLong()) ? 0 : 1.0 / r;
                        break;
                    }
                    r += 1.0 / Insulation.u(behind);
                }
                if (u < 0) u = 1.0 / (r + deep);
                if (u <= 0) continue;
                walls += u;
                faces++;
                kinds[kind.ordinal()]++;
                if (kind != Insulation.Kind.WALL) leaks.add(new Leak(key, d, kind, (float) u));
            }
        }
        if (leaks.size() > MAX_LEAKS) {
            leaks.sort(Comparator.comparingDouble(l -> -l.u()));
            leaks = new ArrayList<>(leaks.subList(0, MAX_LEAKS));
        }
        return new HeatRoom(cells, cells.size(), faces, walls, openings, capped, List.copyOf(leaks), kinds,
                minX, minY, minZ, maxX, maxY, maxZ);
    }

    /**
     * Open sky: at or above the top block that stops movement in the column (leaves and glass roof it over).
     * Outside: open sky and no wall within reach in at least one of the four directions.
     */
    static final class Sky {
        private final Level level;
        private final int reach;
        private final Long2IntOpenHashMap heights = new Long2IntOpenHashMap();
        private final Long2ByteOpenHashMap enclosed = new Long2ByteOpenHashMap();

        Sky(Level level, int reach) {
            this.level = level;
            this.reach = reach;
            heights.defaultReturnValue(Integer.MIN_VALUE);
        }

        boolean open(BlockPos pos) {
            long column = ((long) pos.getX() << 32) ^ (pos.getZ() & 0xFFFFFFFFL);
            int h = heights.get(column);
            if (h == Integer.MIN_VALUE) {
                h = level.getHeight(Heightmap.Types.MOTION_BLOCKING, pos.getX(), pos.getZ());
                heights.put(column, h);
            }
            return pos.getY() >= h;
        }

        boolean outside(BlockPos pos) {
            return open(pos) && !enclosed(pos);
        }

        private boolean enclosed(BlockPos pos) {
            long key = pos.asLong();
            byte known = enclosed.get(key);
            if (known != 0) return known == 1;
            boolean all = true;
            for (Direction d : Direction.Plane.HORIZONTAL) {
                if (!wallWithin(pos, d)) {
                    all = false;
                    break;
                }
            }
            enclosed.put(key, (byte) (all ? 1 : 2));
            return all;
        }

        private boolean wallWithin(BlockPos pos, Direction d) {
            BlockPos.MutableBlockPos m = pos.mutable();
            for (int i = 1; i <= reach; i++) {
                m.move(d);
                if (!level.isLoaded(m)) return false;
                if (Insulation.blocks(level, m, level.getBlockState(m), d)) return true;
            }
            return false;
        }
    }
}
