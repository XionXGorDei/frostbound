package dev.frostbound.escalation.command;

import java.util.Arrays;
import java.util.EnumSet;
import java.util.List;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.LongArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.exceptions.SimpleCommandExceptionType;

import dev.frostbound.escalation.mob.MobScaling;
import dev.frostbound.escalation.mob.Trait;
import dev.frostbound.escalation.mob.TraitEffects;
import dev.frostbound.escalation.siege.FrostNight;
import dev.frostbound.escalation.weather.Blizzard;
import dev.frostbound.escalation.world.DayTicker;
import dev.frostbound.escalation.world.Epoch;
import dev.frostbound.escalation.world.WorldDays;
import net.minecraft.commands.CommandBuildContext;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.ResourceArgument;
import net.minecraft.commands.synchronization.SuggestionProviders;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/** /frost info | day [set n] | blizzard start [s]|stop | night start|stop | elite [entity] [traits] | ruins ... */
public final class FrostCommand {
    private static final SimpleCommandExceptionType NOT_A_MOB =
            new SimpleCommandExceptionType(Component.translatable("command.frostescalation.not_a_mob"));

    private FrostCommand() {}

    /** /frost ruins tp waits for its ruin to be generated. */
    @SubscribeEvent
    public static void tick(ServerTickEvent.Post event) {
        RuinCommands.tick();
    }

    @SubscribeEvent
    public static void stopping(ServerStoppingEvent event) {
        RuinCommands.stop();
    }

    @SubscribeEvent
    public static void register(RegisterCommandsEvent event) {
        CommandDispatcher<CommandSourceStack> d = event.getDispatcher();
        CommandBuildContext context = event.getBuildContext();
        d.register(Commands.literal("frost")
                .then(Commands.literal("info").executes(FrostCommand::info))
                .then(RuinCommands.build())
                .then(Commands.literal("day").requires(s -> s.hasPermission(2))
                        .executes(FrostCommand::info)
                        .then(Commands.literal("set").then(Commands.argument("day", LongArgumentType.longArg(0))
                                .executes(FrostCommand::setDay))))
                .then(Commands.literal("blizzard").requires(s -> s.hasPermission(2))
                        .then(Commands.literal("start")
                                .executes(ctx -> startBlizzard(ctx, -1))
                                .then(Commands.argument("seconds", IntegerArgumentType.integer(5, 3600))
                                        .executes(ctx -> startBlizzard(ctx, IntegerArgumentType.getInteger(ctx, "seconds")))))
                        .then(Commands.literal("stop").executes(FrostCommand::stopBlizzard)))
                .then(Commands.literal("night").requires(s -> s.hasPermission(2))
                        .then(Commands.literal("start").executes(ctx -> {
                            FrostNight.start(ctx.getSource().getServer());
                            return 1;
                        }))
                        .then(Commands.literal("stop").executes(ctx -> {
                            FrostNight.finish(ctx.getSource().getServer(), false);
                            return 1;
                        })))
                .then(Commands.literal("elite").requires(s -> s.hasPermission(2))
                        .executes(ctx -> spawnElite(ctx, EntityType.ZOMBIE, null))
                        .then(Commands.argument("entity", ResourceArgument.resource(context, Registries.ENTITY_TYPE))
                                .suggests(SuggestionProviders.SUMMONABLE_ENTITIES)
                                .executes(ctx -> spawnElite(ctx, ResourceArgument.getSummonableEntityType(ctx, "entity").value(), null))
                                .then(Commands.argument("traits", StringArgumentType.greedyString())
                                        .suggests((ctx, b) -> SharedSuggestionProvider.suggest(allTraitIds(), b))
                                        .executes(ctx -> spawnElite(ctx, ResourceArgument.getSummonableEntityType(ctx, "entity").value(),
                                                StringArgumentType.getString(ctx, "traits").replace(' ', ',')))))));
    }

    private static List<String> allTraitIds() {
        return Arrays.stream(Trait.values()).map(Trait::id).toList();
    }

    private static int info(CommandContext<CommandSourceStack> ctx) {
        WorldDays data = WorldDays.get(ctx.getSource().getServer());
        Epoch epoch = data.epoch();
        long day = data.day();
        long next = data.nextNightDay();
        Component night = data.nightActive() ? Component.translatable("hud.frostescalation.night_active")
                : next < 0 ? Component.translatable("command.frostescalation.no_night")
                : Component.translatable("hud.frostescalation.night_in", Math.max(0, next - day));
        ctx.getSource().sendSuccess(() -> Component.translatable("command.frostescalation.info",
                day, epoch.title(), Math.round(MobScaling.eliteChance(day) * 100), night), false);
        return (int) day;
    }

    private static int setDay(CommandContext<CommandSourceStack> ctx) {
        long day = LongArgumentType.getLong(ctx, "day");
        WorldDays.get(ctx.getSource().getServer()).setDay(day);
        DayTicker.sync(ctx.getSource().getServer());
        ctx.getSource().sendSuccess(() -> Component.translatable("command.frostescalation.day_set", day), true);
        return 1;
    }

    private static int startBlizzard(CommandContext<CommandSourceStack> ctx, int seconds) {
        MinecraftServer server = ctx.getSource().getServer();
        int ticks = seconds > 0 ? seconds * 20 : Blizzard.randomDuration(server.overworld().random);
        Blizzard.start(server, ticks);
        ctx.getSource().sendSuccess(() -> Component.translatable("command.frostescalation.blizzard_started", ticks / 20), true);
        return 1;
    }

    private static int stopBlizzard(CommandContext<CommandSourceStack> ctx) {
        Blizzard.stop(ctx.getSource().getServer());
        return 1;
    }

    /** Spawns an elite of any mob type. Without traits it rolls 1-3 random ones. */
    private static int spawnElite(CommandContext<CommandSourceStack> ctx, EntityType<?> type, String traits) throws CommandSyntaxException {
        ServerLevel level = ctx.getSource().getLevel();
        BlockPos pos = BlockPos.containing(ctx.getSource().getPosition());
        // Spawned with no_elite so the random roll on join does not add its own traits.
        Entity entity = type.create(level, e -> e.getPersistentData().putBoolean(MobScaling.NO_ELITE_TAG, true),
                pos, MobSpawnType.COMMAND, true, false);
        if (!(entity instanceof Mob mob)) {
            if (entity != null) entity.discard();
            throw NOT_A_MOB.create();
        }
        level.addFreshEntityWithPassengers(mob);
        EnumSet<Trait> set = traits == null
                ? MobScaling.rollTraits(mob.getRandom(), 1 + mob.getRandom().nextInt(3))
                : TraitEffects.parse(traits);
        MobScaling.makeElite(mob, set);
        ctx.getSource().sendSuccess(() -> Component.translatable("command.frostescalation.elite_spawned", mob.getDisplayName()), true);
        return 1;
    }
}
