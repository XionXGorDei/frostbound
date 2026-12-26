package dev.frostbound.escalation.command;

import java.util.ArrayList;
import java.util.List;
import java.util.TreeSet;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.atomic.AtomicBoolean;

import com.mojang.brigadier.arguments.FloatArgumentType;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.exceptions.DynamicCommandExceptionType;
import com.mojang.brigadier.exceptions.SimpleCommandExceptionType;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.ruin.RuinData;
import dev.frostbound.escalation.ruin.RuinLocator;
import dev.frostbound.escalation.ruin.RuinPlacer;
import dev.frostbound.escalation.ruin.RuinStructure;
import dev.frostbound.escalation.ruin.Ruins;
import net.minecraft.ChatFormatting;
import net.minecraft.Util;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.HolderSet;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.ClickEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentUtils;
import net.minecraft.network.chat.HoverEvent;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureStart;

/**
 * /frost ruins info | locate &lt;kind&gt; [tier] | tp &lt;kind&gt; &lt;tier&gt; [angle] | view [angle] [zoom] [elevation] |
 * place &lt;kind&gt; &lt;tier&gt; | reset | survey [radius] [list]
 * <p>
 * place builds a ruin right here (ignoring distance and terrain checks) and registers it like a generated one, so
 * guards, discovery and the eye of the storm work. Handy for worlds that were explored before ruins existed.
 */
final class RuinCommands {
    private static final DynamicCommandExceptionType UNKNOWN =
            new DynamicCommandExceptionType(k -> Component.translatable("command.frostescalation.ruin_unknown", k));
    private static final SimpleCommandExceptionType NOT_FOUND =
            new SimpleCommandExceptionType(Component.translatable("command.frostescalation.ruin_not_found"));
    private static final SimpleCommandExceptionType FAILED =
            new SimpleCommandExceptionType(Component.translatable("command.frostescalation.ruin_failed"));
    /** One survey at a time: each one keeps a world generation thread busy. */
    private static final AtomicBoolean SURVEYING = new AtomicBoolean();

    private RuinCommands() {}

    static LiteralArgumentBuilder<CommandSourceStack> build() {
        return Commands.literal("ruins")
                .then(Commands.literal("info").executes(RuinCommands::info))
                .then(Commands.literal("locate").requires(s -> s.hasPermission(2))
                        .then(Commands.argument("kind", StringArgumentType.word()).suggests((ctx, b) -> SharedSuggestionProvider.suggest(kinds(ctx.getSource()), b))
                                .executes(ctx -> locate(ctx, 0))
                                .then(Commands.argument("tier", IntegerArgumentType.integer(1, 3))
                                        .executes(ctx -> locate(ctx, IntegerArgumentType.getInteger(ctx, "tier"))))))
                .then(Commands.literal("tp").requires(s -> s.hasPermission(2))
                        .then(Commands.argument("kind", StringArgumentType.word()).suggests((ctx, b) -> SharedSuggestionProvider.suggest(kinds(ctx.getSource()), b))
                                .then(Commands.argument("tier", IntegerArgumentType.integer(1, 3))
                                        .executes(ctx -> tp(ctx, 225))
                                        .then(Commands.argument("angle", IntegerArgumentType.integer(0, 359))
                                                .executes(ctx -> tp(ctx, IntegerArgumentType.getInteger(ctx, "angle")))))))
                .then(Commands.literal("view").requires(s -> s.hasPermission(2))
                        .executes(ctx -> view(ctx, 225, 1f, 0.8f))
                        .then(Commands.argument("angle", IntegerArgumentType.integer(0, 359))
                                .executes(ctx -> view(ctx, IntegerArgumentType.getInteger(ctx, "angle"), 1f, 0.8f))
                                .then(Commands.argument("zoom", FloatArgumentType.floatArg(0.3f, 4f))
                                        .executes(ctx -> view(ctx, IntegerArgumentType.getInteger(ctx, "angle"), FloatArgumentType.getFloat(ctx, "zoom"), 0.8f))
                                        .then(Commands.argument("elevation", FloatArgumentType.floatArg(0.1f, 3f))
                                                .executes(ctx -> view(ctx, IntegerArgumentType.getInteger(ctx, "angle"),
                                                        FloatArgumentType.getFloat(ctx, "zoom"), FloatArgumentType.getFloat(ctx, "elevation")))))))
                .then(Commands.literal("place").requires(s -> s.hasPermission(2))
                        .then(Commands.argument("kind", StringArgumentType.word()).suggests((ctx, b) -> SharedSuggestionProvider.suggest(kinds(ctx.getSource()), b))
                                .then(Commands.argument("tier", IntegerArgumentType.integer(1, 3)).executes(RuinCommands::place))))
                .then(Commands.literal("reset").requires(s -> s.hasPermission(2)).executes(RuinCommands::reset))
                .then(Commands.literal("survey").requires(s -> s.hasPermission(2))
                        .executes(ctx -> survey(ctx, 3000, false))
                        .then(Commands.argument("radius", IntegerArgumentType.integer(200, 20000))
                                .executes(ctx -> survey(ctx, IntegerArgumentType.getInteger(ctx, "radius"), false))
                                .then(Commands.literal("list")
                                        .executes(ctx -> survey(ctx, IntegerArgumentType.getInteger(ctx, "radius"), true)))));
    }

    private static List<Holder.Reference<Structure>> ruins(CommandSourceStack source) {
        List<Holder.Reference<Structure>> out = new ArrayList<>();
        source.registryAccess().registryOrThrow(Registries.STRUCTURE).holders()
                .filter(h -> h.value() instanceof RuinStructure).forEach(out::add);
        return out;
    }

    private static List<String> kinds(CommandSourceStack source) {
        TreeSet<String> set = new TreeSet<>();
        for (Holder.Reference<Structure> h : ruins(source)) set.add(((RuinStructure) h.value()).kind());
        return List.copyOf(set);
    }

    /** All structures of this kind, or just the one at this tier (tier 0 = any). */
    private static List<Holder<Structure>> matching(CommandSourceStack source, String kind, int tier) throws CommandSyntaxException {
        List<Holder<Structure>> out = new ArrayList<>();
        for (Holder.Reference<Structure> h : ruins(source)) {
            RuinStructure ruin = (RuinStructure) h.value();
            if (ruin.kind().equals(kind) && (tier == 0 || ruin.tier() == tier)) out.add(h);
        }
        if (out.isEmpty()) throw UNKNOWN.create(kind + (tier > 0 ? " T" + tier : ""));
        return out;
    }

    private static RuinLocator.Hit nearest(CommandSourceStack source, List<Holder<Structure>> structures) throws CommandSyntaxException {
        RuinLocator.Hit hit = RuinLocator.find(source.getLevel(), HolderSet.direct(structures), BlockPos.containing(source.getPosition()), 32, false);
        if (hit == null) throw NOT_FOUND.create();
        return hit;
    }

    private static int info(CommandContext<CommandSourceStack> ctx) {
        CommandSourceStack source = ctx.getSource();
        ServerLevel level = source.getLevel();
        List<Ruins.Found> near = Ruins.nearby(level, BlockPos.containing(source.getPosition()), 128);
        if (near.isEmpty()) {
            source.sendSuccess(() -> Component.translatable("command.frostescalation.ruin_none_near"), false);
            return 0;
        }
        Ruins.Found f = near.get(0);
        RuinData.Entry entry = RuinData.get(level).peek(f.key());
        boolean guarded = entry != null && entry.guarded;
        int finders = entry == null ? 0 : entry.found.size();
        BlockPos c = f.box().getCenter();
        source.sendSuccess(() -> Component.translatable("command.frostescalation.ruin_info",
                Ruins.kindName(f.ruin()).copy().withStyle(ChatFormatting.GOLD), Ruins.tierName(f.ruin().tier()),
                Math.round(f.distance()), coords(c),
                Component.translatable(guarded ? "command.frostescalation.ruin_guard_woken" : "command.frostescalation.ruin_guard_asleep"),
                finders), false);
        return 1;
    }

    private static int locate(CommandContext<CommandSourceStack> ctx, int tier) throws CommandSyntaxException {
        CommandSourceStack source = ctx.getSource();
        String kind = StringArgumentType.getString(ctx, "kind");
        RuinLocator.Hit found = nearest(source, matching(source, kind, tier));
        RuinStructure ruin = (RuinStructure) found.structure().value();
        BlockPos pos = found.centre();
        int dist = Mth.floor(Math.sqrt(pos.distToLowCornerSqr(source.getPosition().x, pos.getY(), source.getPosition().z)));
        source.sendSuccess(() -> Component.translatable("command.frostescalation.ruin_located",
                Ruins.kindName(ruin).copy().withStyle(ChatFormatting.GOLD), Ruins.tierName(ruin.tier()), coords(pos), dist), false);
        return dist;
    }

    /** Teleports to a viewpoint over the nearest ruin of this kind and tier, looking at it. Generates it first. */
    private static int tp(CommandContext<CommandSourceStack> ctx, int angle) throws CommandSyntaxException {
        CommandSourceStack source = ctx.getSource();
        ServerPlayer player = source.getPlayerOrException();
        ServerLevel level = source.getLevel();
        String kind = StringArgumentType.getString(ctx, "kind");
        int tier = IntegerArgumentType.getInteger(ctx, "tier");
        RuinLocator.Hit found = nearest(source, matching(source, kind, tier));
        BoundingBox box = Ruins.footprint(found.start());
        // Generate every chunk the ruin covers so it is really there when we arrive.
        for (int x = box.minX() >> 4; x <= box.maxX() >> 4; x++) {
            for (int z = box.minZ() >> 4; z <= box.maxZ() >> 4; z++) level.getChunk(x, z);
        }
        lookAt(player, level, box, angle, 1f, 0.8f);
        RuinStructure ruin = (RuinStructure) found.structure().value();
        source.sendSuccess(() -> Component.translatable("command.frostescalation.ruin_tp",
                Ruins.kindName(ruin), Ruins.tierName(ruin.tier()), coords(box.getCenter()),
                box.getXSpan() + "×" + box.getZSpan() + "×" + box.getYSpan()), false);
        return 1;
    }

    /** Viewpoint over the nearest loaded ruin: from this compass angle, zoom 1 = the whole ruin in frame. */
    private static int view(CommandContext<CommandSourceStack> ctx, int angle, float zoom, float elevation) throws CommandSyntaxException {
        CommandSourceStack source = ctx.getSource();
        ServerPlayer player = source.getPlayerOrException();
        List<Ruins.Found> near = Ruins.nearby(source.getLevel(), BlockPos.containing(source.getPosition()), 160);
        if (near.isEmpty()) throw NOT_FOUND.create();
        Ruins.Found f = near.get(0);
        lookAt(player, source.getLevel(), f.box(), angle, zoom, elevation);
        source.sendSuccess(() -> Component.translatable("command.frostescalation.ruin_tp", Ruins.kindName(f.ruin()),
                Ruins.tierName(f.ruin().tier()), coords(f.box().getCenter()),
                f.box().getXSpan() + "×" + f.box().getZSpan() + "×" + f.box().getYSpan()), false);
        return 1;
    }

    /** elevation: camera height over the ruin as a share of the horizontal distance (0.8 is about 40 degrees down). */
    private static void lookAt(ServerPlayer player, ServerLevel level, BoundingBox box, int angle, float zoom, float elevation) {
        BlockPos c = box.getCenter();
        double reach = (Math.max(box.getXSpan(), box.getZSpan()) * 0.8 + 8) / zoom;
        double a = Math.toRadians(angle);
        double x = c.getX() + 0.5 + Math.sin(a) * reach;
        double z = c.getZ() + 0.5 - Math.cos(a) * reach;
        double lookY = box.minY() + Math.min(box.getYSpan(), 10) * 0.35;
        int ground = level.getHeight(Heightmap.Types.MOTION_BLOCKING, Mth.floor(x), Mth.floor(z));
        double y = Math.max(ground + 3, lookY + reach * elevation);
        double dx = c.getX() + 0.5 - x;
        double dz = c.getZ() + 0.5 - z;
        float yaw = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90f;
        float pitch = (float) -(Mth.atan2(lookY - y, Math.sqrt(dx * dx + dz * dz)) * Mth.RAD_TO_DEG);
        player.teleportTo(level, x, y, z, yaw, pitch);
    }

    private static int place(CommandContext<CommandSourceStack> ctx) throws CommandSyntaxException {
        CommandSourceStack source = ctx.getSource();
        String kind = StringArgumentType.getString(ctx, "kind");
        int tier = IntegerArgumentType.getInteger(ctx, "tier");
        Holder<Structure> holder = matching(source, kind, tier).get(0);
        StructureStart start = RuinPlacer.place(source.getLevel(), holder, BlockPos.containing(source.getPosition()));
        if (!start.isValid()) throw FAILED.create();
        BlockPos centre = Ruins.footprint(start).getCenter();
        source.sendSuccess(() -> Component.translatable("command.frostescalation.ruin_placed",
                Ruins.kindName((RuinStructure) holder.value()), Ruins.tierName(tier), coords(centre)), true);
        return 1;
    }

    /**
     * Which ruins the grid puts down around here and why spots get turned down, from the generator alone. That takes up
     * to a minute, so it runs on a worker thread and the command returns at once. The answer goes to the player who asked
     * and, line by line, to the server log: RCON only gets what a command says before it returns.
     */
    private static int survey(CommandContext<CommandSourceStack> ctx, int radius, boolean list) {
        CommandSourceStack source = ctx.getSource();
        if (!SURVEYING.compareAndSet(false, true)) {
            source.sendFailure(Component.literal("A ruin survey is already running"));
            return 0;
        }
        ServerLevel level = source.getLevel();
        BlockPos from = BlockPos.containing(source.getPosition());
        MinecraftServer server = source.getServer();
        ServerPlayer player = source.getPlayer();
        source.sendSuccess(() -> Component.literal("Ruin survey within " + radius + " of " + from.toShortString()
                + " started, the answer comes " + (player != null ? "in chat and " : "") + "in the server log"), false);
        CompletableFuture.supplyAsync(() -> RuinLocator.survey(level, from, radius), Util.backgroundExecutor())
                .whenComplete((s, error) -> {
                    SURVEYING.set(false);
                    List<String> lines;
                    if (error == null) {
                        lines = report(s, radius, list);
                        lines.forEach(line -> FrostEscalation.LOGGER.info("[ruin survey] {}", line));
                    } else {
                        FrostEscalation.LOGGER.error("Ruin survey failed", error);
                        lines = List.of("Ruin survey failed: " + error);
                    }
                    if (player != null) server.execute(() -> {
                        if (!player.hasDisconnected()) lines.forEach(line -> player.sendSystemMessage(Component.literal(line)));
                    });
                });
        return 1;
    }

    private static List<String> report(RuinLocator.Survey s, int radius, boolean list) {
        List<String> lines = new ArrayList<>();
        int total = s.placed().values().stream().mapToInt(Integer::intValue).sum();
        lines.add("Ruins within " + radius + ": " + total + " of " + s.cells() + " cells (grid skipped " + s.gridSkipped()
                + ", nothing fit " + s.empty() + ")");
        lines.add("Placed: " + s.placed());
        lines.add("Turned down: " + s.rejected());
        lines.add("Nearest: " + String.join(", ", s.nearestByKind()));
        s.byStructure().forEach((name, verdicts) -> lines.add("  " + name + " " + verdicts));
        lines.add("Biomes tried (+ = placed): " + s.biomes());
        if (list) s.sites().forEach(site -> lines.add("site " + site));
        return lines;
    }

    private static int reset(CommandContext<CommandSourceStack> ctx) {
        CommandSourceStack source = ctx.getSource();
        ServerLevel level = source.getLevel();
        List<Ruins.Found> near = Ruins.nearby(level, BlockPos.containing(source.getPosition()), 64);
        if (near.isEmpty()) {
            source.sendSuccess(() -> Component.translatable("command.frostescalation.ruin_none_near"), false);
            return 0;
        }
        RuinData.get(level).reset(near.get(0).key());
        source.sendSuccess(() -> Component.translatable("command.frostescalation.ruin_reset", Ruins.kindName(near.get(0).ruin())), true);
        return 1;
    }

    private static Component coords(BlockPos pos) {
        return ComponentUtils.wrapInSquareBrackets(Component.translatable("chat.coordinates", pos.getX(), "~", pos.getZ()))
                .withStyle(s -> s.withColor(ChatFormatting.GREEN)
                        .withClickEvent(new ClickEvent(ClickEvent.Action.SUGGEST_COMMAND, "/tp @s " + pos.getX() + " ~ " + pos.getZ()))
                        .withHoverEvent(new HoverEvent(HoverEvent.Action.SHOW_TEXT, Component.translatable("chat.coordinates.tooltip"))));
    }
}
