package dev.frostbound.escalation.underfrost;

import java.util.Arrays;
import java.util.Map;
import java.util.TreeMap;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;

import dev.frostbound.escalation.underfrost.portal.CryoPortalShape;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.coordinates.BlockPosArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Holder;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.Climate;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.RandomState;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

/**
 * Admin commands: /underfrost tp [x z], /underfrost light <pos>, /underfrost survey [radius] [step]. The survey
 * evaluates the terrain noise without generating chunks: land share, biome shares and height spread over an area,
 * so the noise settings in tools/underfrost_datagen.py can be tuned with numbers instead of flights.
 */
public final class UnderfrostCommands {
    private UnderfrostCommands() {}

    public static void register(RegisterCommandsEvent event) {
        CommandDispatcher<CommandSourceStack> d = event.getDispatcher();
        d.register(Commands.literal("underfrost").requires(s -> s.hasPermission(2))
                .then(Commands.literal("tp").executes(ctx -> tp(ctx, null, null))
                        .then(Commands.argument("x", IntegerArgumentType.integer()).then(Commands.argument("z", IntegerArgumentType.integer())
                                .executes(ctx -> tp(ctx, IntegerArgumentType.getInteger(ctx, "x"), IntegerArgumentType.getInteger(ctx, "z"))))))
                .then(Commands.literal("light").then(Commands.argument("pos", BlockPosArgument.blockPos()).executes(UnderfrostCommands::light)))
                .then(Commands.literal("survey").executes(ctx -> survey(ctx, 2048, 32))
                        .then(Commands.argument("radius", IntegerArgumentType.integer(64, 20000)).executes(ctx -> survey(ctx, IntegerArgumentType.getInteger(ctx, "radius"), 32))
                                .then(Commands.argument("step", IntegerArgumentType.integer(4, 512))
                                        .executes(ctx -> survey(ctx, IntegerArgumentType.getInteger(ctx, "radius"), IntegerArgumentType.getInteger(ctx, "step")))))));
    }

    private static ServerLevel underfrost(CommandSourceStack source) {
        ServerLevel level = source.getServer().getLevel(Underfrost.LEVEL);
        if (level == null) throw new IllegalStateException("the Underfrost dimension is not loaded");
        return level;
    }

    private static int tp(CommandContext<CommandSourceStack> ctx, Integer x, Integer z) throws CommandSyntaxException {
        ServerPlayer player = ctx.getSource().getPlayerOrException();
        ServerLevel level = underfrost(ctx.getSource());
        int tx = x != null ? x : (int) Math.floor(player.getX() / 8.0);
        int tz = z != null ? z : (int) Math.floor(player.getZ() / 8.0);
        ChunkGenerator generator = level.getChunkSource().getGenerator();
        int y = generator.getBaseHeight(tx, tz, Heightmap.Types.MOTION_BLOCKING, level, level.getChunkSource().randomState());
        player.teleportTo(level, tx + 0.5, y + 1, tz + 0.5, player.getYRot(), player.getXRot());
        ctx.getSource().sendSuccess(() -> Component.literal("Underfrost " + tx + " " + (y + 1) + " " + tz), true);
        return 1;
    }

    private static int light(CommandContext<CommandSourceStack> ctx) {
        BlockPos pos = BlockPosArgument.getBlockPos(ctx, "pos");
        var shape = CryoPortalShape.findEmpty(ctx.getSource().getLevel(), pos, Direction.Axis.X);
        if (shape.isEmpty()) {
            ctx.getSource().sendFailure(Component.literal("no empty cryo frame around " + pos.toShortString()));
            return 0;
        }
        shape.get().createPortalBlocks();
        ctx.getSource().sendSuccess(() -> Component.literal("portal lit, " + shape.get().area() + " blocks"), true);
        return 1;
    }

    private static int survey(CommandContext<CommandSourceStack> ctx, int radius, int step) {
        ServerLevel level = underfrost(ctx.getSource());
        ChunkGenerator generator = level.getChunkSource().getGenerator();
        RandomState random = level.getChunkSource().randomState();
        Climate.Sampler sampler = random.sampler();
        BlockPos center = BlockPos.containing(ctx.getSource().getPosition());
        int cx = Underfrost.is(ctx.getSource().getLevel()) ? center.getX() : center.getX() / 8;
        int cz = Underfrost.is(ctx.getSource().getLevel()) ? center.getZ() : center.getZ() / 8;
        int sea = level.getSeaLevel();
        Map<String, Integer> biomes = new TreeMap<>();
        int n = (2 * radius / step + 1) * (2 * radius / step + 1);
        int[] heights = new int[n];
        int i = 0;
        int land = 0;
        for (int x = cx - radius; x <= cx + radius; x += step) {
            for (int z = cz - radius; z <= cz + radius; z += step) {
                int h = generator.getBaseHeight(x, z, Heightmap.Types.OCEAN_FLOOR_WG, level, random);
                heights[i++] = h;
                if (h >= sea) land++;
                Holder<Biome> biome = generator.getBiomeSource().getNoiseBiome(x >> 2, 40, z >> 2, sampler);
                biomes.merge(biome.unwrapKey().map(k -> k.location().getPath()).orElse("?"), 1, Integer::sum);
            }
        }
        int[] sorted = Arrays.copyOf(heights, i);
        Arrays.sort(sorted);
        int total = i;
        StringBuilder out = new StringBuilder();
        out.append(String.format("Underfrost survey around %d %d, radius %d, step %d (%d columns)%n", cx, cz, radius, step, total));
        out.append(String.format("land %d%%  height p10 %d  p50 %d  p90 %d  max %d%n", 100 * land / total, sorted[total / 10],
                sorted[total / 2], sorted[total * 9 / 10], sorted[total - 1]));
        biomes.forEach((k, v) -> out.append(String.format("  %s %d%%%n", k, 100 * v / total)));
        String text = out.toString();
        ctx.getSource().sendSuccess(() -> Component.literal(text), false);
        return land;
    }
}
