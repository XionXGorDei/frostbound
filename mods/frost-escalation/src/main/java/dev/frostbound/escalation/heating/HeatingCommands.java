package dev.frostbound.escalation.heating;

import java.util.Locale;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.coordinates.BlockPosArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

/**
 * Test commands (operators):
 * /frost heating build boiler|reactor &lt;pos&gt; &lt;facing&gt; [tier] — places, forms and fuels a machine;
 * /frost heating info — the nearest heat source: tier, flags, radiators on its main, their rooms.
 */
final class HeatingCommands {
    private HeatingCommands() {}

    static void register(RegisterCommandsEvent event) {
        event.getDispatcher().register(Commands.literal("frost").then(Commands.literal("heating").requires(s -> s.hasPermission(2))
                .then(Commands.literal("info").executes(HeatingCommands::info))
                .then(Commands.literal("click").executes(HeatingCommands::click))
                .then(Commands.literal("charge").executes(HeatingCommands::charge))
                .then(Commands.literal("pipes").then(Commands.argument("from", BlockPosArgument.blockPos())
                        .then(Commands.argument("to", BlockPosArgument.blockPos())
                                .executes(ctx -> pipes(ctx, false))
                                .then(Commands.literal("insulated").executes(ctx -> pipes(ctx, true))))))
                .then(Commands.literal("build").then(Commands.argument("machine", StringArgumentType.word())
                        .then(Commands.argument("pos", BlockPosArgument.blockPos())
                                .then(Commands.argument("facing", StringArgumentType.word())
                                        .executes(ctx -> build(ctx, 1))
                                        .then(Commands.argument("tier", IntegerArgumentType.integer(1, 3))
                                                .executes(ctx -> build(ctx, IntegerArgumentType.getInteger(ctx, "tier"))))))))));
    }

    private static int build(CommandContext<CommandSourceStack> ctx, int tier) throws CommandSyntaxException {
        ServerLevel level = ctx.getSource().getLevel();
        BlockPos heart = BlockPosArgument.getLoadedBlockPos(ctx, "pos");
        Direction facing = Direction.byName(StringArgumentType.getString(ctx, "facing").toLowerCase(Locale.ROOT));
        String machine = StringArgumentType.getString(ctx, "machine");
        if (facing == null || facing.getAxis().isVertical()) {
            ctx.getSource().sendFailure(Component.literal("facing must be north, east, south or west"));
            return 0;
        }
        MachineHeartBlock block;
        Multiblock<?> pattern;
        if (machine.equals("boiler")) {
            block = Heating.BOILER_HEART.get();
            pattern = Heating.BOILER_PATTERN;
        } else if (machine.equals("reactor")) {
            block = Heating.REACTOR_CONTROLLER.get();
            pattern = Heating.REACTOR_PATTERN;
        } else {
            ctx.getSource().sendFailure(Component.literal("machine must be boiler or reactor"));
            return 0;
        }
        for (Multiblock.Entry<?> e : pattern.entries()) {
            Multiblock.Kind kind = (Multiblock.Kind) e.kind();
            level.setBlock(Multiblock.toWorld(heart, facing, e.local()), kind.block().defaultBlockState(), Block.UPDATE_ALL);
        }
        BlockState state = block.defaultBlockState().setValue(MachineHeartBlock.FACING, facing);
        level.setBlock(heart, state, Block.UPDATE_ALL);
        pattern.form(level, heart, facing);
        if (level.getBlockEntity(heart) instanceof HeatSourceBlockEntity source) {
            source.setTier(tier);
            source.onFormed();
            if (source instanceof BoilerBlockEntity boiler) {
                for (int i = 0; i < 3; i++) boiler.fuelHandler().insertItem(i, new ItemStack(Items.COAL, 64), false);
            } else if (source instanceof ReactorBlockEntity reactor) {
                reactor.fill();
            }
        }
        ctx.getSource().sendSuccess(() -> Component.literal("Built a tier " + tier + " " + machine + " at " + heart.toShortString()), true);
        return 1;
    }

    /** A straight line of heat pipes, joined properly (as if placed by hand one by one). */
    private static int pipes(CommandContext<CommandSourceStack> ctx, boolean insulated) throws CommandSyntaxException {
        ServerLevel level = ctx.getSource().getLevel();
        BlockPos a = BlockPosArgument.getLoadedBlockPos(ctx, "from"), b = BlockPosArgument.getLoadedBlockPos(ctx, "to");
        HeatPipeBlock block = insulated ? Heating.INSULATED_HEAT_PIPE.get() : Heating.HEAT_PIPE.get();
        java.util.List<BlockPos> line = new java.util.ArrayList<>();
        BlockPos.betweenClosed(a, b).forEach(p -> line.add(p.immutable()));
        for (BlockPos p : line) level.setBlock(p, block.defaultBlockState(), Block.UPDATE_ALL);
        for (BlockPos p : line) {
            BlockState s = level.getBlockState(p);
            for (Direction d : Direction.values()) s = s.setValue(HeatPipeBlock.SIDES.get(d), HeatPipeBlock.joins(level.getBlockState(p.relative(d)), d));
            level.setBlock(p, s, Block.UPDATE_ALL);
        }
        ctx.getSource().sendSuccess(() -> Component.literal("Placed " + line.size() + " heat pipes"), true);
        return line.size();
    }

    /** Opens the window of the nearest machine for the player running the command. */
    private static int click(CommandContext<CommandSourceStack> ctx) throws CommandSyntaxException {
        HeatSourceBlockEntity s = nearest(ctx);
        if (s == null) {
            ctx.getSource().sendFailure(Component.literal("No boiler or reactor within 48 blocks"));
            return 0;
        }
        s.open(ctx.getSource().getPlayerOrException());
        return 1;
    }

    /** Fills the energy of every reactor and cryo condenser within 48 blocks (there is no generator in a dev run). */
    private static int charge(CommandContext<CommandSourceStack> ctx) {
        ServerLevel level = ctx.getSource().getLevel();
        BlockPos c = BlockPos.containing(ctx.getSource().getPosition());
        int n = 0;
        for (BlockPos p : BlockPos.betweenClosed(c.offset(-48, -16, -48), c.offset(48, 16, 48))) {
            if (level.getBlockEntity(p) instanceof ReactorBlockEntity r) {
                r.energy().receiveEnergy(Integer.MAX_VALUE, false);
                n++;
            } else if (level.getBlockEntity(p) instanceof CryoCondenserBlockEntity k) {
                k.energy().receiveEnergy(Integer.MAX_VALUE, false);
                n++;
            }
        }
        int count = n;
        ctx.getSource().sendSuccess(() -> Component.literal("Charged " + count + " machines"), true);
        return n;
    }

    private static HeatSourceBlockEntity nearest(CommandContext<CommandSourceStack> ctx) {
        ServerLevel level = ctx.getSource().getLevel();
        Vec3 at = ctx.getSource().getPosition();
        HeatSourceBlockEntity best = null;
        double bestD = 64 * 64;
        BlockPos c = BlockPos.containing(at);
        for (BlockPos p : BlockPos.betweenClosed(c.offset(-48, -16, -48), c.offset(48, 16, 48))) {
            if (level.getBlockEntity(p) instanceof HeatSourceBlockEntity s) {
                double d = p.distToCenterSqr(at);
                if (d < bestD) {
                    bestD = d;
                    best = s;
                }
            }
        }
        return best;
    }

    private static int info(CommandContext<CommandSourceStack> ctx) {
        ServerLevel level = ctx.getSource().getLevel();
        Vec3 at = ctx.getSource().getPosition();
        HeatSourceBlockEntity best = null;
        double bestD = 64 * 64;
        BlockPos c = BlockPos.containing(at);
        for (BlockPos p : BlockPos.betweenClosed(c.offset(-48, -16, -48), c.offset(48, 16, 48))) {
            if (level.getBlockEntity(p) instanceof HeatSourceBlockEntity s) {
                double d = p.distToCenterSqr(at);
                if (d < bestD) {
                    bestD = d;
                    best = s;
                }
            }
        }
        if (best == null) {
            ctx.getSource().sendFailure(Component.literal("No boiler or reactor within 48 blocks"));
            return 0;
        }
        StringBuilder sb = new StringBuilder();
        sb.append(best instanceof BoilerBlockEntity ? "Boiler " : "Reactor ").append(best.getBlockPos().toShortString())
                .append(" tier ").append(best.tier());
        int flags = best.data.get(HeatSourceBlockEntity.D_FLAGS);
        sb.append(String.format(Locale.ROOT, " | flags %d core %d%% load %d%% main %s out %.1f",
                flags, best.data.get(HeatSourceBlockEntity.D_CORE), best.data.get(HeatSourceBlockEntity.D_LOAD),
                air(best.data.get(HeatSourceBlockEntity.D_AIR)), best.data.get(HeatSourceBlockEntity.D_OUT) / 10.0));
        HeatNetwork.Result net = best.network();
        sb.append(" | pipes ").append(net.pipes()).append(", radiators ").append(net.links().size());
        for (HeatNetwork.Link l : net.links()) {
            if (level.getBlockEntity(l.radiator()) instanceof RadiatorBlockEntity r) {
                sb.append(String.format(Locale.ROOT, " | %s d%d t%.3f room %s load %d%%", l.radiator().toShortString(), l.distance(),
                        l.transmit(), Double.isNaN(r.roomCelsius()) ? "-" : String.format(Locale.ROOT, "%.1f", r.roomCelsius()),
                        Math.round(r.load() * 100)));
            }
        }
        String text = sb.toString();
        ctx.getSource().sendSuccess(() -> Component.literal(text), false);
        return 1;
    }

    private static String air(int v) {
        return v == HeatSourceBlockEntity.NO_ROOM ? "-" : String.format(Locale.ROOT, "%.1f", v / 10.0);
    }
}
