package dev.frostbound.escalation.villager;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.context.CommandContext;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.entity.npc.VillagerData;
import net.minecraft.world.entity.npc.VillagerProfession;
import net.minecraft.world.entity.npc.VillagerTrades;
import net.minecraft.world.entity.npc.VillagerTrades.ItemListing;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.MapItem;
import net.minecraft.world.item.trading.MerchantOffer;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

/**
 * /frost villagers trades: writes the final trade lists of every profession and the wandering trader to
 * logs/frostescalation-trades.txt (map trades are described, not searched).
 * /frost villagers mapbench &lt;kind&gt; [rings]: times a map search (prediction and confirmation) from where the command runs,
 * on the server thread and without taking the target.
 */
final class VillagerCommands {
    private VillagerCommands() {}

    static void register(RegisterCommandsEvent event) {
        CommandDispatcher<CommandSourceStack> d = event.getDispatcher();
        d.register(Commands.literal("frost").then(Commands.literal("villagers").requires(s -> s.hasPermission(2))
                .then(Commands.literal("trades").executes(VillagerCommands::trades))
                .then(Commands.literal("mapbench").then(Commands.argument("kind", com.mojang.brigadier.arguments.StringArgumentType.word())
                        .suggests((c, b) -> SharedSuggestionProvider.suggest(Arrays.stream(StructureMaps.Kind.values())
                                .map(k -> k.name().toLowerCase(Locale.ROOT)), b))
                        .executes(ctx -> mapbench(ctx, -1))
                        .then(Commands.argument("rings", IntegerArgumentType.integer(1, 64))
                                .executes(ctx -> mapbench(ctx, IntegerArgumentType.getInteger(ctx, "rings"))))))));
    }

    private static int trades(CommandContext<CommandSourceStack> ctx) {
        ServerLevel level = ctx.getSource().getLevel();
        List<String> out = new ArrayList<>();
        RandomSource random = RandomSource.create(1);
        Villager dummy = EntityType.VILLAGER.create(level);
        if (dummy == null) return 0;
        BlockPos at = BlockPos.containing(ctx.getSource().getPosition());
        dummy.moveTo(at.getX() + 0.5, at.getY(), at.getZ() + 0.5);
        int count = 0;
        for (VillagerProfession profession : BuiltInRegistries.VILLAGER_PROFESSION) {
            var levels = VillagerTrades.TRADES.get(profession);
            out.add("== " + BuiltInRegistries.VILLAGER_PROFESSION.getKey(profession));
            if (levels == null) continue;
            dummy.setVillagerData(new VillagerData(WinterTypes.TAIGA.get(), profession, 1));
            for (int l = 1; l <= 5; l++) {
                ItemListing[] listings = levels.get(l);
                if (listings == null) continue;
                for (ItemListing listing : listings) {
                    out.add("  L" + l + "  " + describe(listing, dummy, random));
                    count++;
                }
            }
        }
        out.add("== wandering trader (5 of level 1, 1 of level 2)");
        for (int l = 1; l <= 2; l++) {
            ItemListing[] listings = VillagerTrades.WANDERING_TRADER_TRADES.get(l);
            if (listings == null) continue;
            for (ItemListing listing : listings) {
                out.add("  L" + l + "  " + describe(listing, dummy, random));
                count++;
            }
        }
        Path file = level.getServer().getServerDirectory().resolve("logs").resolve("frostescalation-trades.txt");
        try {
            Files.createDirectories(file.getParent());
            Files.write(file, out, StandardCharsets.UTF_8);
        } catch (IOException e) {
            FrostEscalation.LOGGER.warn("could not write {}", file, e);
        }
        int n = count;
        ctx.getSource().sendSuccess(() -> Component.literal(n + " trades written to " + file), false);
        return n;
    }

    private static String describe(ItemListing listing, Villager dummy, RandomSource random) {
        String source = listing.getClass().getName();
        if (listing instanceof StructureMaps.MapListing map) {
            return "map " + map.kind().name().toLowerCase(Locale.ROOT) + " for " + map.emeralds() + " emeralds" + (map.compass() ? " + compass" : "")
                    + " (uses " + map.maxUses() + ", xp " + map.xp() + ")";
        }
        if (listing instanceof Listings.Guarded guarded) {
            MerchantOffer offer = null;
            try {
                offer = guarded.inner().getOffer(dummy, random);
            } catch (Exception ignored) {
            }
            String inner = describe(guarded.inner(), dummy, random);
            return offer != null && Listings.banned(offer.getResult()) ? "NEVER SOLD (neverSell): " + inner : inner;
        }
        if (listing.getClass().getSimpleName().contains("Map")) return "(not searched) " + source;
        try {
            MerchantOffer offer = listing.getOffer(dummy, random);
            if (offer == null) return "(no offer) " + source;
            StringBuilder s = new StringBuilder();
            s.append(stack(offer.getCostA()));
            if (!offer.getCostB().isEmpty()) s.append(" + ").append(stack(offer.getCostB()));
            s.append(" -> ").append(stack(offer.getResult()));
            s.append("  (uses ").append(offer.getMaxUses()).append(", xp ").append(offer.getXp()).append(", x")
                    .append(offer.getPriceMultiplier()).append(")");
            if (!source.startsWith("dev.frostbound")) s.append("  [").append(source).append("]");
            return s.toString();
        } catch (Exception e) {
            return "(error " + e + ") " + source;
        }
    }

    private static String stack(ItemStack stack) {
        String id = BuiltInRegistries.ITEM.getKey(stack.getItem()).toString();
        String extra = stack.getComponentsPatch().isEmpty() ? "" : " " + stack.getComponentsPatch();
        return stack.getCount() + " " + id + (extra.length() > 160 ? extra.substring(0, 160) + "..." : extra);
    }

    private static int mapbench(CommandContext<CommandSourceStack> ctx, int rings) {
        String name = com.mojang.brigadier.arguments.StringArgumentType.getString(ctx, "kind");
        StructureMaps.Kind kind;
        try {
            kind = StructureMaps.Kind.valueOf(name.toUpperCase(Locale.ROOT));
        } catch (IllegalArgumentException e) {
            ctx.getSource().sendFailure(Component.literal("unknown kind " + name));
            return 0;
        }
        ServerLevel level = ctx.getSource().getLevel();
        BlockPos from = BlockPos.containing(ctx.getSource().getPosition());
        int r = rings > 0 ? rings : StructureMaps.ruinKind(kind) ? VillagersConfig.ruinRings() : VillagersConfig.settlementRings();
        StructureMaps.Bench bench = StructureMaps.bench(level, kind, from, r);
        long preview = 0;
        if (bench.found() != null) {
            long t = System.nanoTime();
            ItemStack map = MapItem.create(level, bench.found().getX(), bench.found().getZ(), (byte) 2, true, true);
            StructureMaps.preview(level, map, 4);
            preview = (System.nanoTime() - t) / 1_000_000;
        }
        BlockPos found = bench.found();
        String result = String.format(Locale.ROOT, "MAPBENCH %s rings=%d from=%s search=%dms candidates=%d confirm=%dms preview=%dms found=%s dist=%d",
                kind, r, from.toShortString(), bench.searchMs(), bench.candidates(), bench.confirmMs(), preview,
                found == null ? "none" : found.toShortString(), found == null ? -1 : (int) Math.sqrt(found.distSqr(from)));
        FrostEscalation.LOGGER.info(result);
        ctx.getSource().sendSuccess(() -> Component.literal(result), false);
        return found == null ? 0 : 1;
    }
}
