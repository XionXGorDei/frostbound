package dev.frostbound.escalation.command;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.LongArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;

import dev.frostbound.escalation.mob.MobScaling;
import dev.frostbound.escalation.mob.Trait;
import dev.frostbound.escalation.mob.TraitEffects;
import dev.frostbound.escalation.world.DayTicker;
import dev.frostbound.escalation.world.Epoch;
import dev.frostbound.escalation.world.WorldDays;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.core.BlockPos;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

/** /frost info | day [set n] | elite [traits] */
public final class FrostCommand {
    private FrostCommand() {}

    @SubscribeEvent
    public static void register(RegisterCommandsEvent event) {
        CommandDispatcher<CommandSourceStack> d = event.getDispatcher();
        d.register(Commands.literal("frost")
                .then(Commands.literal("info").executes(FrostCommand::info))
                .then(Commands.literal("day").requires(s -> s.hasPermission(2))
                        .executes(FrostCommand::info)
                        .then(Commands.literal("set").then(Commands.argument("day", LongArgumentType.longArg(0))
                                .executes(FrostCommand::setDay))))
                .then(Commands.literal("elite").requires(s -> s.hasPermission(2))
                        .executes(ctx -> spawnElite(ctx, String.join(",", allTraitIds())))
                        .then(Commands.argument("traits", StringArgumentType.greedyString())
                                .suggests((ctx, b) -> SharedSuggestionProvider.suggest(allTraitIds(), b))
                                .executes(ctx -> spawnElite(ctx, StringArgumentType.getString(ctx, "traits").replace(' ', ','))))));
    }

    private static java.util.List<String> allTraitIds() {
        return java.util.Arrays.stream(Trait.values()).map(Trait::id).toList();
    }

    private static int info(CommandContext<CommandSourceStack> ctx) {
        WorldDays data = WorldDays.get(ctx.getSource().getServer());
        Epoch epoch = data.epoch();
        long day = data.day();
        ctx.getSource().sendSuccess(() -> Component.translatable("command.frostescalation.info",
                day, epoch.title(), Math.round(MobScaling.eliteChance(day) * 100)), false);
        return (int) day;
    }

    private static int setDay(CommandContext<CommandSourceStack> ctx) {
        long day = LongArgumentType.getLong(ctx, "day");
        WorldDays.get(ctx.getSource().getServer()).setDay(day);
        DayTicker.sync(ctx.getSource().getServer());
        ctx.getSource().sendSuccess(() -> Component.translatable("command.frostescalation.day_set", day), true);
        return 1;
    }

    private static int spawnElite(CommandContext<CommandSourceStack> ctx, String traits) {
        ServerLevel level = ctx.getSource().getLevel();
        BlockPos pos = BlockPos.containing(ctx.getSource().getPosition());
        // Spawned with no_elite so the random roll does not override the requested traits.
        Zombie zombie = EntityType.ZOMBIE.create(level, z -> z.getPersistentData().putBoolean(MobScaling.NO_ELITE_TAG, true),
                pos, MobSpawnType.COMMAND, true, false);
        if (zombie == null) return 0;
        level.addFreshEntityWithPassengers(zombie);
        MobScaling.makeElite(zombie, TraitEffects.parse(traits));
        return 1;
    }
}
