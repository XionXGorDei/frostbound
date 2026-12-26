package dev.frostbound.escalation.furnace;

import java.util.Locale;

import javax.annotation.Nullable;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.coordinates.BlockPosArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

/**
 * Operator commands for testing the furnace: /frost furnace info, /frost furnace tier <1-3>,
 * /frost furnace build <pos> <facing> [tier] [cold] (places all the blocks, forms it and puts coal in unless cold),
 * /frost furnace click (what a click of the player on the nearest heart does: form it, show the ghosts or open it).
 */
public final class FurnaceCommands {
    private FurnaceCommands() {}

    static void register(RegisterCommandsEvent event) {
        event.getDispatcher().register(Commands.literal("frost").then(Commands.literal("furnace").requires(s -> s.hasPermission(2))
                .then(Commands.literal("info").executes(FurnaceCommands::info))
                .then(Commands.literal("click").executes(FurnaceCommands::click))
                .then(Commands.literal("tier").then(Commands.argument("tier", IntegerArgumentType.integer(1, 3))
                        .executes(ctx -> tier(ctx, IntegerArgumentType.getInteger(ctx, "tier")))))
                .then(Commands.literal("build").then(Commands.argument("pos", BlockPosArgument.blockPos())
                        .then(Commands.argument("facing", StringArgumentType.word())
                                .suggests((c, b) -> SharedSuggestionProvider.suggest(new String[] {"north", "east", "south", "west"}, b))
                                .executes(ctx -> build(ctx, 1, true))
                                .then(Commands.argument("tier", IntegerArgumentType.integer(1, 3))
                                        .executes(ctx -> build(ctx, IntegerArgumentType.getInteger(ctx, "tier"), true))
                                        .then(Commands.literal("cold").executes(ctx -> build(ctx, IntegerArgumentType.getInteger(ctx, "tier"), false)))))))));
    }

    @Nullable
    private static SettlementFurnaceBlockEntity nearest(CommandSourceStack source) {
        ServerLevel level = source.getLevel();
        Vec3 at = source.getPosition();
        ChunkPos centre = new ChunkPos(BlockPos.containing(at));
        SettlementFurnaceBlockEntity best = null;
        double bestDist = 48 * 48;
        for (int cx = centre.x - 3; cx <= centre.x + 3; cx++) {
            for (int cz = centre.z - 3; cz <= centre.z + 3; cz++) {
                if (!level.hasChunk(cx, cz)) continue;
                LevelChunk chunk = level.getChunk(cx, cz);
                for (BlockEntity be : chunk.getBlockEntities().values()) {
                    if (!(be instanceof SettlementFurnaceBlockEntity furnace)) continue;
                    double d = be.getBlockPos().getCenter().distanceToSqr(at);
                    if (d < bestDist) {
                        bestDist = d;
                        best = furnace;
                    }
                }
            }
        }
        return best;
    }

    private static int info(CommandContext<CommandSourceStack> ctx) {
        SettlementFurnaceBlockEntity f = nearest(ctx.getSource());
        if (f == null) {
            ctx.getSource().sendFailure(Component.literal("No furnace within 48 blocks"));
            return 0;
        }
        HeatRoom r = f.room();
        double[] factors = FurnaceWeather.openingFactors(ctx.getSource().getLevel());
        double openings = 0;
        for (double o : r.openings()) openings += o;
        String text = String.format(Locale.ROOT,
                "Furnace %s tier %d lit=%s draft=%s | room %.1f C, outside %.1f C, power %.0f%% | air %d/%d (reach %d)%s, faces %d, "
                        + "UA walls %.1f + openings %.1f = %.1f (now %.1f), C %.0f | leaks open %d, gaps %d, thin %d, glass/metal %d",
                f.getBlockPos().toShortString(), f.tier(), f.getBlockState().getValue(FurnaceHeartBlock.LIT), !f.noDraft(),
                f.roomCelsius(), f.outsideCelsius(), f.power() * 100, r.volume(),
                FurnaceConfig.tierValue(FurnaceConfig.MAX_VOLUME, f.tier()), FurnaceConfig.tierValue(FurnaceConfig.REACH, f.tier()),
                r.capped() ? " CAPPED" : "", r.faces(), r.walls(), openings, r.walls() + openings, r.ua(factors), r.capacity(),
                r.kinds()[Insulation.Kind.OPEN.ordinal()], r.kinds()[Insulation.Kind.LEAKY.ordinal()],
                r.kinds()[Insulation.Kind.THIN.ordinal()], r.kinds()[Insulation.Kind.POOR.ordinal()]);
        ctx.getSource().sendSuccess(() -> Component.literal(text), false);
        return 1;
    }

    private static int click(CommandContext<CommandSourceStack> ctx) throws CommandSyntaxException {
        net.minecraft.server.level.ServerPlayer player = ctx.getSource().getPlayerOrException();
        SettlementFurnaceBlockEntity f = nearest(ctx.getSource());
        if (f == null) {
            ctx.getSource().sendFailure(Component.literal("No furnace within 48 blocks"));
            return 0;
        }
        FurnaceHeartBlock.click(ctx.getSource().getLevel(), f.getBlockPos(), f.getBlockState(), player);
        return 1;
    }

    private static int tier(CommandContext<CommandSourceStack> ctx, int tier) {
        SettlementFurnaceBlockEntity f = nearest(ctx.getSource());
        if (f == null) {
            ctx.getSource().sendFailure(Component.literal("No furnace within 48 blocks"));
            return 0;
        }
        f.setTier(tier);
        ctx.getSource().sendSuccess(() -> Component.literal("Furnace at " + f.getBlockPos().toShortString() + " is tier " + tier), true);
        return 1;
    }

    private static int build(CommandContext<CommandSourceStack> ctx, int tier, boolean fuel) throws CommandSyntaxException {
        ServerLevel level = ctx.getSource().getLevel();
        BlockPos heart = BlockPosArgument.getLoadedBlockPos(ctx, "pos");
        Direction facing = Direction.byName(StringArgumentType.getString(ctx, "facing"));
        if (facing == null || facing.getAxis().isVertical()) {
            ctx.getSource().sendFailure(Component.literal("facing must be north, east, south or west"));
            return 0;
        }
        for (FurnacePattern.Entry e : FurnacePattern.ENTRIES) {
            level.setBlock(FurnacePattern.toWorld(heart, facing, e.local()), e.kind().block().defaultBlockState(), Block.UPDATE_ALL);
        }
        level.setBlock(heart, Furnaces.HEART.get().defaultBlockState().setValue(FurnaceHeartBlock.FACING, facing), Block.UPDATE_ALL);
        FurnacePattern.form(level, heart, facing);
        if (level.getBlockEntity(heart) instanceof SettlementFurnaceBlockEntity f) {
            f.setTier(tier);
            if (fuel) for (int i = 0; i < 3; i++) f.fuelHandler().insertItem(i, new ItemStack(Items.COAL_BLOCK, 64), false);
            f.onFormed();
        }
        ctx.getSource().sendSuccess(() -> Component.literal("Built a tier " + tier + " furnace at " + heart.toShortString()), true);
        return 1;
    }
}
