package dev.frostbound.escalation.station;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.CompletableFuture;

import javax.annotation.Nullable;

import dev.frostbound.escalation.furnace.UpgradeCost;
import dev.frostbound.escalation.heating.FormedMachine;
import dev.frostbound.escalation.heating.MachineHeartBlock;
import dev.frostbound.escalation.heating.Multiblock;
import dev.frostbound.escalation.ruin.RuinData;
import dev.frostbound.escalation.ruin.RuinLocator;
import dev.frostbound.escalation.weather.Blizzard;
import net.minecraft.ChatFormatting;
import net.minecraft.Util;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.animal.horse.TraderLlama;
import net.minecraft.world.entity.npc.WanderingTrader;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.MapItem;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.saveddata.maps.MapDecorationTypes;
import net.minecraft.world.level.saveddata.maps.MapItemSavedData;
import net.minecraft.world.phys.AABB;

/**
 * The radio mast. Its height (sections above the footing, the antenna on top) gives its range. On a scan it surveys
 * the ruins within the range from the world seed in the background (RuinLocator.survey, no chunks loaded) and lists
 * the nearest sixteen; a map to the chosen one costs a sheet of paper, a caravan of winter traders costs emeralds and
 * comes once a week. A weather station near the mast has its warnings carried to everyone in the range.
 */
public class RadioBlockEntity extends BlockEntity implements MenuProvider, FormedMachine {
    public static final String[] KINDS = {"wagons", "greenhouse", "camp", "pylon", "station", "boiler", "warehouse", "derrick", "factory",
            "icebreaker"};
    public static final int MAX_RUINS = 16;
    public static final int FLAG_NO_ANTENNA = 1, FLAG_SCANNING = 2, FLAG_CARAVAN_READY = 4, FLAG_SCANNED = 8;
    public static final int D_FLAGS = 0, D_RANGE = 1, D_SECTIONS = 2, D_SCAN = 3, D_CARAVAN = 4, D_COUNT = 5, D_SELECTED = 6, D_RUINS = 7,
            DATA_COUNT = D_RUINS + MAX_RUINS * 3;
    public static final int BUTTON_SCAN = 0, BUTTON_MAP = 1, BUTTON_CARAVAN = 2, BUTTON_SELECT = 10;

    public record Ruin(String kind, int tier, BlockPos pos, boolean found) {}

    /** Formed masts with an antenna, per dimension: position -> range. The weather stations look here. */
    private static final Map<ResourceKey<Level>, Map<BlockPos, Integer>> MASTS = new HashMap<>();

    private final List<Ruin> ruins = new ArrayList<>();
    private int ticks, sections, range, selected = -1, scanTicks;
    private boolean antenna;
    private long lastCaravan = -1_000_000;
    @Nullable
    private CompletableFuture<RuinLocator.Survey> survey;

    private final ContainerData data = new ContainerData() {
        @Override
        public int get(int i) {
            if (i >= D_RUINS && i < DATA_COUNT) {
                int k = (i - D_RUINS) / 3, f = (i - D_RUINS) % 3;
                if (k >= ruins.size()) return 0;
                Ruin r = ruins.get(k);
                return switch (f) {
                    case 0 -> (r.pos().getX() - worldPosition.getX()) / 8;
                    case 1 -> (r.pos().getZ() - worldPosition.getZ()) / 8;
                    default -> Math.max(0, kindIndex(r.kind())) | (Math.min(3, r.tier()) << 4) | (r.found() ? 64 : 0);
                };
            }
            return switch (i) {
                case D_FLAGS -> flags();
                case D_RANGE -> range / 16;
                case D_SECTIONS -> sections;
                case D_SCAN -> survey != null ? Math.min(99, scanTicks * 100 / 200) : 100;
                case D_CARAVAN -> caravanHoursLeft();
                case D_COUNT -> ruins.size();
                case D_SELECTED -> selected;
                default -> 0;
            };
        }

        @Override
        public void set(int i, int value) {}

        @Override
        public int getCount() {
            return DATA_COUNT;
        }
    };

    public RadioBlockEntity(BlockPos pos, BlockState state) {
        super(Stations.RADIO_BE.get(), pos, state);
    }

    static int kindIndex(String kind) {
        for (int i = 0; i < KINDS.length; i++) if (KINDS[i].equals(kind)) return i;
        return -1;
    }

    // ------------------------------------------------------------------ ticking

    public static void serverTick(Level level, BlockPos pos, BlockState state, RadioBlockEntity be) {
        if (!state.getValue(MachineHeartBlock.FORMED)) return;
        be.ticks++;
        if (be.survey != null) {
            be.scanTicks++;
            // the sweep takes ten seconds even when the survey is quicker, so the scan reads like a scan
            if (be.survey.isDone() && be.scanTicks >= 200) be.finishScan((ServerLevel) level);
        }
        if (be.ticks % 100 == 1) be.rescan((ServerLevel) level);
    }

    /** Counts the mast: sections from the footing up, the antenna on top. */
    private void rescan(ServerLevel level) {
        Direction facing = getBlockState().getValue(MachineHeartBlock.FACING);
        BlockPos foot = Multiblock.toWorld(worldPosition, facing, new BlockPos(0, 0, 1));
        int n = 0;
        BlockPos.MutableBlockPos p = foot.mutable().move(0, 1, 0);
        while (level.getBlockState(p).is(Stations.MAST_SECTION.get()) && n < 64) {
            n++;
            p.move(0, 1, 0);
        }
        sections = n;
        antenna = level.getBlockState(p).is(Stations.MAST_ANTENNA.get());
        int extra = Math.max(0, Math.min(n, StationConfig.RADIO_MAX_SECTIONS.get()) - RadioKind.MIN_SECTIONS);
        range = antenna ? StationConfig.RADIO_BASE_RANGE.get() + extra * StationConfig.RADIO_RANGE_PER_SECTION.get() : 0;
        Map<BlockPos, Integer> masts = MASTS.computeIfAbsent(level.dimension(), k -> new HashMap<>());
        if (range > 0) masts.put(worldPosition, range);
        else masts.remove(worldPosition);
        if (antenna && ruins.isEmpty() && survey == null && ticks < 200) scan(level);
        setChanged();
    }

    private int flags() {
        int f = 0;
        if (!antenna) f |= FLAG_NO_ANTENNA;
        if (survey != null) f |= FLAG_SCANNING;
        if (caravanHoursLeft() == 0) f |= FLAG_CARAVAN_READY;
        if (!ruins.isEmpty()) f |= FLAG_SCANNED;
        return f;
    }

    private int caravanHoursLeft() {
        if (level == null) return 0;
        long left = lastCaravan + StationConfig.RADIO_CARAVAN_COOLDOWN.get() - level.getGameTime();
        return left <= 0 ? 0 : (int) Math.min(Short.MAX_VALUE, (left + 999) / 1000);
    }

    // ------------------------------------------------------------------ the buttons

    public void scan(ServerLevel level) {
        if (survey != null || range <= 0) return;
        BlockPos from = worldPosition;
        int r = range;
        scanTicks = 0;
        survey = CompletableFuture.supplyAsync(() -> RuinLocator.survey(level, from, r), Util.backgroundExecutor());
        level.playSound(null, worldPosition, SoundEvents.BEACON_AMBIENT, SoundSource.BLOCKS, 0.6f, 1.6f);
    }

    private void finishScan(ServerLevel level) {
        RuinLocator.Survey result;
        try {
            result = survey.join();
        } catch (RuntimeException e) {
            result = null;
        }
        survey = null;
        ruins.clear();
        if (result == null) return;
        RuinData data = RuinData.get(level);
        List<Ruin> all = new ArrayList<>();
        for (String site : result.sites()) {
            String[] parts = site.split(" ");
            if (parts.length < 5) continue;
            try {
                BlockPos pos = new BlockPos(Integer.parseInt(parts[2]), Integer.parseInt(parts[3]), Integer.parseInt(parts[4]));
                RuinData.Entry entry = data.peek(ChunkPos.asLong(pos.getX() >> 4, pos.getZ() >> 4));
                all.add(new Ruin(parts[0], Integer.parseInt(parts[1]), pos, entry != null && !entry.found.isEmpty()));
            } catch (NumberFormatException ignored) {
                // a site that does not parse is left out
            }
        }
        all.sort(Comparator.comparingDouble(r -> r.pos().distSqr(worldPosition)));
        for (int i = 0; i < all.size() && i < MAX_RUINS; i++) ruins.add(all.get(i));
        selected = ruins.isEmpty() ? -1 : 0;
        level.playSound(null, worldPosition, SoundEvents.NOTE_BLOCK_BELL.value(), SoundSource.BLOCKS, 0.7f, 1.8f);
        setChanged();
    }

    public void select(int index) {
        if (index >= 0 && index < ruins.size()) selected = index;
    }

    /** A map to the chosen ruin for a sheet of paper from the player's pockets. */
    public void map(ServerPlayer player) {
        if (selected < 0 || selected >= ruins.size() || !(level instanceof ServerLevel server)) return;
        List<UpgradeCost> cost = UpgradeCost.of(StationConfig.RADIO_MAP_COST.get());
        if (!UpgradeCost.canPay(player, cost)) {
            player.displayClientMessage(Component.translatable("message.frostescalation.radio.map_cost").withStyle(ChatFormatting.RED), true);
            return;
        }
        UpgradeCost.pay(player, cost);
        Ruin ruin = ruins.get(selected);
        ItemStack map = MapItem.create(server, ruin.pos().getX(), ruin.pos().getZ(), (byte) 2, true, true);
        MapItem.renderBiomePreviewMap(server, map);
        MapItemSavedData.addTargetDecoration(map, ruin.pos(), "+", MapDecorationTypes.RED_X);
        map.set(DataComponents.ITEM_NAME, Component.translatable("item.frostescalation.radio_map",
                Component.translatable("ruin.frostescalation." + ruin.kind())));
        if (!player.getInventory().add(map)) player.drop(map, false);
        server.playSound(null, worldPosition, SoundEvents.UI_CARTOGRAPHY_TABLE_TAKE_RESULT, SoundSource.BLOCKS, 0.8f, 1f);
    }

    /** Calls the traders: a wandering trader of the winter trades with two llamas comes to the mast. */
    public void caravan(ServerPlayer player) {
        if (!(level instanceof ServerLevel server) || caravanHoursLeft() > 0 || range <= 0) return;
        List<UpgradeCost> cost = UpgradeCost.of(StationConfig.RADIO_CARAVAN_COST.get());
        if (!UpgradeCost.canPay(player, cost)) {
            player.displayClientMessage(Component.translatable("message.frostescalation.radio.caravan_cost").withStyle(ChatFormatting.RED), true);
            return;
        }
        BlockPos spot = Blizzard.surfaceSpot(server, worldPosition, server.random, 10, 18);
        if (spot == null) {
            player.displayClientMessage(Component.translatable("message.frostescalation.radio.caravan_no_room").withStyle(ChatFormatting.RED), true);
            return;
        }
        WanderingTrader trader = EntityType.WANDERING_TRADER.create(server);
        if (trader == null) return;
        UpgradeCost.pay(player, cost);
        trader.moveTo(spot.getX() + 0.5, spot.getY(), spot.getZ() + 0.5, server.random.nextFloat() * 360, 0);
        trader.finalizeSpawn(server, server.getCurrentDifficultyAt(spot), MobSpawnType.EVENT, null);
        trader.setDespawnDelay(StationConfig.RADIO_CARAVAN_STAY.get());
        trader.setWanderTarget(worldPosition);
        server.addFreshEntity(trader);
        for (int k = 0; k < 2; k++) {
            TraderLlama llama = EntityType.TRADER_LLAMA.create(server);
            if (llama == null) continue;
            llama.moveTo(spot.getX() + 0.5 + (k == 0 ? 1.5 : -1.5), spot.getY(), spot.getZ() + 0.5, 0, 0);
            llama.finalizeSpawn(server, server.getCurrentDifficultyAt(spot), MobSpawnType.EVENT, null);
            llama.setLeashedTo(trader, true);
            server.addFreshEntity(llama);
        }
        lastCaravan = server.getGameTime();
        setChanged();
        for (ServerPlayer p : server.players()) {
            if (p.distanceToSqr(worldPosition.getX(), worldPosition.getY(), worldPosition.getZ()) < 96 * 96) {
                p.displayClientMessage(Component.translatable("message.frostescalation.radio.caravan").withStyle(ChatFormatting.GOLD), false);
            }
        }
        server.playSound(null, spot, SoundEvents.WANDERING_TRADER_YES, SoundSource.NEUTRAL, 1f, 1f);
    }

    public int info(int index) {
        return data.get(index);
    }

    /** The range of a working radio mast within 48 blocks of a position, 0 if there is none (for weather stations). */
    public static int rangeNear(Level level, BlockPos pos) {
        Map<BlockPos, Integer> masts = MASTS.get(level.dimension());
        if (masts == null) return 0;
        int best = 0;
        for (Map.Entry<BlockPos, Integer> e : masts.entrySet()) {
            if (e.getKey().distSqr(pos) <= 48 * 48) best = Math.max(best, e.getValue());
        }
        return best;
    }

    @Override
    public void forget() {
        if (level != null) {
            Map<BlockPos, Integer> masts = MASTS.get(level.dimension());
            if (masts != null) masts.remove(worldPosition);
        }
    }

    @Override
    public void setRemoved() {
        super.setRemoved();
        forget();
    }

    @Override
    public void onChunkUnloaded() {
        super.onChunkUnloaded();
        forget();
    }

    public String summary() {
        StringBuilder b = new StringBuilder(String.format(Locale.ROOT, "sections %d, antenna %b, range %d | scanning %b | caravan in %d h | %d ruins:",
                sections, antenna, range, survey != null, caravanHoursLeft(), ruins.size()));
        for (Ruin r : ruins) {
            b.append(String.format(Locale.ROOT, " [%s T%d %d m%s]", r.kind(), r.tier(), (int) Math.sqrt(r.pos().distSqr(worldPosition)),
                    r.found() ? " found" : ""));
        }
        return b.toString();
    }

    @Override
    public void open(ServerPlayer player) {
        if (level instanceof ServerLevel server) rescan(server);
        player.openMenu(this, buf -> buf.writeBlockPos(worldPosition));
    }

    @Override
    public Component getDisplayName() {
        return Component.translatable("container.frostescalation.radio_station");
    }

    @Nullable
    @Override
    public AbstractContainerMenu createMenu(int id, Inventory inventory, Player player) {
        return new RadioMenu(id, inventory, worldPosition, data);
    }

    @Override
    public AABB renderBox() {
        return new AABB(worldPosition).inflate(4, 0, 5).expandTowards(0, 8, 0);
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.putLong("LastCaravan", lastCaravan);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        if (tag.contains("LastCaravan")) lastCaravan = tag.getLong("LastCaravan");
    }

}
