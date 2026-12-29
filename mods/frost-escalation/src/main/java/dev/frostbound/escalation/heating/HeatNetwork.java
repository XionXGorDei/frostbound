package dev.frostbound.escalation.heating;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;

import it.unimi.dsi.fastutil.longs.LongOpenHashSet;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;

/**
 * The heat main of one source: a walk along the heat pipes from its outlets, nearest first, that finds the radiators
 * it reaches; water goes on through a radiator (radiators side by side make a row). Every pipe block lets through
 * (1 - loss) of the heat, so far and bare mains cost fuel.
 */
public final class HeatNetwork {
    /** A radiator on the main: how much of the heat sent reaches it, and how many pipe blocks away it is. */
    public record Link(BlockPos radiator, double transmit, int distance) {}

    public record Result(List<Link> links, int pipes, boolean tooLong, boolean tooMany) {
        public static final Result EMPTY = new Result(List.of(), 0, false, false);
    }

    private record Node(BlockPos pos, int distance, double transmit) {}

    private HeatNetwork() {}

    public static Result trace(Level level, Collection<BlockPos> outlets, int maxLength, int maxRadiators) {
        List<Link> links = new ArrayList<>();
        LongOpenHashSet seen = new LongOpenHashSet();
        ArrayDeque<Node> queue = new ArrayDeque<>();
        for (BlockPos o : outlets) seen.add(o.asLong());
        for (BlockPos o : outlets) {
            for (Direction d : Direction.values()) {
                BlockPos n = o.relative(d);
                if (seen.contains(n.asLong()) || !level.isLoaded(n)) continue;
                BlockState s = level.getBlockState(n);
                if (s.getBlock() instanceof HeatPipeBlock pipe) {
                    seen.add(n.asLong());
                    queue.add(new Node(n, 1, 1 - pipe.loss()));
                }
            }
        }
        boolean tooLong = false, tooMany = false;
        int pipes = 0;
        while (!queue.isEmpty()) {
            Node node = queue.poll();
            BlockState state = level.getBlockState(node.pos());
            boolean radiator = state.getBlock() instanceof RadiatorBlock;
            if (!radiator && !(state.getBlock() instanceof HeatPipeBlock)) continue;
            if (!radiator) pipes++;
            for (Direction d : Direction.values()) {
                BlockPos n = node.pos().relative(d);
                long key = n.asLong();
                if (seen.contains(key) || !level.isLoaded(n)) continue;
                BlockState s = level.getBlockState(n);
                if (radiator) {
                    // water goes on through a radiator: to a pipe at its back or sides, or to the next radiator in a row
                    boolean on = s.getBlock() instanceof HeatPipeBlock ? HeatPipeBlock.joins(state, d.getOpposite())
                            : s.getBlock() instanceof RadiatorBlock && s.getValue(RadiatorBlock.FACING) == state.getValue(RadiatorBlock.FACING)
                            && d.getAxis() != state.getValue(RadiatorBlock.FACING).getAxis() && d.getAxis().isHorizontal();
                    if (!on) continue;
                } else if (!HeatPipeBlock.joins(s, d)) {
                    // the neighbours decide, not the drawn arms (a pipe placed by a command may not show them yet)
                    continue;
                }
                if (s.getBlock() instanceof HeatPipeBlock pipe) {
                    if (node.distance() + 1 > maxLength) {
                        tooLong = true;
                        continue;
                    }
                    seen.add(key);
                    queue.add(new Node(n, node.distance() + 1, node.transmit() * (1 - pipe.loss())));
                } else if (s.getBlock() instanceof RadiatorBlock) {
                    seen.add(key);
                    if (links.size() >= maxRadiators) {
                        tooMany = true;
                        continue;
                    }
                    links.add(new Link(n.immutable(), node.transmit(), node.distance()));
                    queue.add(new Node(n, node.distance(), node.transmit()));
                }
            }
        }
        return new Result(List.copyOf(links), pipes, tooLong, tooMany);
    }
}
