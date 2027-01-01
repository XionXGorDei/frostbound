package dev.frostbound.escalation.greenhouse;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.OptionalDouble;

import javax.annotation.Nullable;

import dev.frostbound.escalation.furnace.FurnaceConfig;
import dev.frostbound.escalation.furnace.FurnaceRooms;
import dev.frostbound.escalation.furnace.HeatRoom;
import dev.frostbound.escalation.furnace.OutsideTemperature;
import dev.frostbound.escalation.furnace.UpgradeCost;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.component.DataComponentMap;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.FarmBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * The working part of a climate controller. Every two seconds it finds its room (HeatRoom, the same flood fill as the
 * furnaces) and what is in it: crops, empty beds, open water, humidifiers, sprinklers. Every second it works out:
 * <ul>
 * <li>the air: the heated room the controller stands in (furnace, boiler room, radiator), else the outside air;</li>
 * <li>light: the share of crops bright enough to grow (sky through glass by day, or grow lamps);</li>
 * <li>humidity: dry winter air, wetter with open water and humidifiers, drier the warmer the air;</li>
 * <li>growth: temperature x humidity x the tier; crops (GreenhouseZones) get that share of their normal growth.</li>
 * </ul>
 * Below the frost line the crops lose growth.
 */
public class ClimateControllerBlockEntity extends BlockEntity implements MenuProvider {
    public static final int MAP = 54;
    /** Last data slot: how good the conditions are (%), growth against the tier's best; the growth bar shows it. */
    public static final int D_CONDITIONS = 10 + MAP / 4 + 1;
    public static final int DATA_COUNT = D_CONDITIONS + 1;
    public static final int NO_ROOM = Short.MIN_VALUE;
    public static final int FLAG_ROOM = 1, FLAG_COLD = 2, FLAG_FROST = 4, FLAG_DARK = 8, FLAG_DRY = 16, FLAG_WET = 32;
    /** Bed states on the map: 0 none, 1 growing, 2 ripe, 3 empty farmland, 4 dry, 5 freezing. */
    public static final int BED_GROWING = 1, BED_RIPE = 2, BED_EMPTY = 3, BED_DRY = 4, BED_FROST = 5;

    private int tier = 1;
    private HeatRoom room = HeatRoom.NONE;
    private final List<BlockPos> crops = new ArrayList<>();
    private final List<BlockPos> beds = new ArrayList<>();
    private final List<BlockPos> humidifiers = new ArrayList<>();
    private final List<BlockPos> sprinklers = new ArrayList<>();
    private int water;
    private double air = Double.NaN, outC, humidity = Double.NaN, light, growth, closure;
    private double trendFrom = Double.NaN;
    private int trend, ticks, scanTimer;
    private final int[] map = new int[MAP];

    private final ContainerData data = new ContainerData() {
        @Override
        public int get(int i) {
            if (i >= 10 && i < 10 + MAP / 4 + 1) {
                int v = 0;
                for (int k = 0; k < 4; k++) {
                    int idx = (i - 10) * 4 + k;
                    if (idx < MAP) v |= (map[idx] & 7) << (k * 3);
                }
                return v;
            }
            return switch (i) {
                case 0 -> tier;
                case 1 -> flags();
                case 2 -> room.exists() && !Double.isNaN(air) ? (int) Math.round(air * 10) : NO_ROOM;
                case 3 -> trend;
                case 4 -> (int) Math.round(closure * 100);
                case 5 -> (int) Math.round(light * 100);
                case 6 -> Double.isNaN(humidity) ? 0 : (int) Math.round(humidity);
                case 7 -> (int) Math.round(growth * 100);
                case 8 -> crops.size();
                case 9 -> (int) Math.round(outC * 10);
                case D_CONDITIONS -> {
                    double best = GreenhouseConfig.tierD(GreenhouseConfig.SPEED, tier);
                    yield best > 0 ? (int) Math.round(Math.min(1, growth / best) * 100) : 0;
                }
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

    public ClimateControllerBlockEntity(BlockPos pos, BlockState state) {
        super(Greenhouses.CONTROLLER_BE.get(), pos, state);
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, ClimateControllerBlockEntity be) {
        be.tick((ServerLevel) level);
    }

    private void tick(ServerLevel level) {
        ticks++;
        if (--scanTimer <= 0) {
            scanTimer = FurnaceConfig.SCAN_INTERVAL.get();
            rescan(level);
        }
        if (ticks % 20 == 0) step(level);
    }

    private BlockPos front() {
        return worldPosition.relative(getBlockState().getValue(ClimateControllerBlock.FACING));
    }

    private void rescan(ServerLevel level) {
        room = HeatRoom.scan(level, List.of(worldPosition), worldPosition.getY() + 1, worldPosition,
                GreenhouseConfig.tier(GreenhouseConfig.VOLUME, tier), GreenhouseConfig.tier(GreenhouseConfig.REACH, tier));
        crops.clear();
        beds.clear();
        humidifiers.clear();
        sprinklers.clear();
        water = 0;
        BlockPos.MutableBlockPos c = new BlockPos.MutableBlockPos();
        for (long key : room.cells()) {
            c.set(key);
            BlockState s = level.getBlockState(c);
            if (s.is(GreenhouseZones.CROPS)) {
                crops.add(c.immutable());
                beds.add(c.immutable());
            } else if (s.isAir() && level.getBlockState(c.below()).getBlock() instanceof FarmBlock) {
                beds.add(c.immutable());
            } else if (s.is(Greenhouses.HUMIDIFIER.get())) {
                humidifiers.add(c.immutable());
            } else if (s.is(Greenhouses.SPRINKLER.get())) {
                sprinklers.add(c.immutable());
            }
            if (s.getFluidState().is(FluidTags.WATER) || level.getFluidState(c.below()).is(FluidTags.WATER)) water++;
        }
        beds.sort(Comparator.comparingInt((BlockPos p) -> p.getZ()).thenComparingInt(BlockPos::getX).thenComparingInt(BlockPos::getY));
        double ua = room.ua(new double[] {1, 1, 1, 1, 1, 1});
        double open = 0;
        for (double o : room.openings()) open += o;
        closure = !room.exists() ? 0 : ua <= 0 ? 1 : Math.max(0, 1 - open / ua);
    }

    private void step(ServerLevel level) {
        outC = OutsideTemperature.at(level, new BlockPos(worldPosition.getX(),
                level.getHeight(Heightmap.Types.MOTION_BLOCKING, worldPosition.getX(), worldPosition.getZ()) + 1, worldPosition.getZ()));
        if (!room.exists()) {
            air = Double.NaN;
            growth = 0;
            light = 0;
            GreenhouseZones.remove(level, worldPosition);
            setChanged();
            return;
        }
        air = airTemperature(level);
        if (ticks % 100 == 0 || Double.isNaN(trendFrom)) {
            double d = Double.isNaN(trendFrom) ? 0 : air - trendFrom;
            trend = d > 0.3 ? 1 : d < -0.3 ? -1 : 0;
            trendFrom = air;
        }
        // light: crops bright enough to grow (vanilla needs 9)
        int lit = 0;
        for (BlockPos p : crops) if (level.getMaxLocalRawBrightness(p) >= 9) lit++;
        light = crops.isEmpty() ? (level.getMaxLocalRawBrightness(front()) >= 9 ? 1 : 0) : lit / (double) crops.size();
        // humidity moves a tenth of the way to what the room's water, machines and heat make of it
        double vol = Math.max(1, room.volume());
        double target = GreenhouseConfig.HUMID_BASE.get()
                + GreenhouseConfig.HUMID_WATER.get() * Math.min(1, water * GreenhouseConfig.WATER_PER_AIR.get() / vol)
                - GreenhouseConfig.HEAT_DRY.get() * Math.max(0, air - 15);
        double one = GreenhouseConfig.HUMIDIFIER.get() * Math.min(1, GreenhouseConfig.HUMIDIFIER_AIR.get() / vol);
        for (BlockPos p : humidifiers) {
            if (level.getBlockEntity(p) instanceof HumidifierBlockEntity h && h.working()) target += h.drying() ? -one : one;
        }
        for (BlockPos p : sprinklers) {
            BlockState s = level.getBlockState(p);
            if (s.hasProperty(SprinklerBlock.ACTIVE) && s.getValue(SprinklerBlock.ACTIVE)) target += GreenhouseConfig.SPRINKLER_HUMID.get();
        }
        target = Math.max(3, Math.min(100, target));
        humidity = Double.isNaN(humidity) ? target : humidity + (target - humidity) * 0.1;

        double speed = GreenhouseConfig.tierD(GreenhouseConfig.SPEED, tier);
        growth = temperatureFactor(air) * humidityFactor(humidity) * speed;
        GreenhouseZones.put(level, worldPosition, new GreenhouseZones.Zone(room, growth, tier == 1));

        if (air < GreenhouseConfig.FROST.get() && ticks % 200 == 0) freeze(level);
        if (growth > 1) bonus(level, growth - 1);
        drawMap(level);
        setChanged();
    }

    /** The air of the heated room the controller (or its crops) stands in; else a Cold Sweat hearth's warmth; else
     *  the outside air. */
    private double airTemperature(ServerLevel level) {
        List<BlockPos> cells = airCells();
        for (BlockPos p : cells) {
            OptionalDouble c = FurnaceRooms.celsiusAt(level, p);
            if (c.isPresent()) return c.getAsDouble();
        }
        if (HearthWarmth.reaches(level, cells)) return Math.max(outC, GreenhouseConfig.HEARTH_AIR.get());
        return outC;
    }

    /** Where the air is read: the cell in front of the controller and the first crops. */
    private List<BlockPos> airCells() {
        List<BlockPos> cells = new ArrayList<>(9);
        cells.add(front());
        for (int i = 0; i < crops.size() && i < 8; i++) cells.add(crops.get(i));
        return cells;
    }

    public static double temperatureFactor(double t) {
        double from = GreenhouseConfig.GROW_FROM.get(), best = GreenhouseConfig.BEST_FROM.get(), to = GreenhouseConfig.BEST_TO.get(),
                hot = GreenhouseConfig.HOT.get();
        if (t < from) return 0;
        if (t < best) return 0.3 + 0.7 * (t - from) / Math.max(0.1, best - from);
        if (t <= to) return 1;
        if (t < hot) return 1 - 0.67 * (t - to) / Math.max(0.1, hot - to);
        return 0.33;
    }

    public static double humidityFactor(double h) {
        double dry = GreenhouseConfig.DRY_FROM.get(), wet = GreenhouseConfig.WET_FROM.get();
        if (h < dry) return 0.3 + 0.7 * h / Math.max(1, dry);
        if (h <= wet) return 1;
        return Math.max(0.5, 1 - 0.5 * (h - wet) / Math.max(1, 100 - wet));
    }

    /** Frost: a quarter of the crops lose a stage of growth every ten seconds. */
    private void freeze(ServerLevel level) {
        for (BlockPos p : crops) {
            if (level.random.nextFloat() > 0.25f) continue;
            BlockState s = level.getBlockState(p);
            IntegerProperty age = ageOf(s);
            if (age != null && s.getValue(age) > 0) level.setBlock(p, s.setValue(age, s.getValue(age) - 1), Block.UPDATE_CLIENTS);
        }
    }

    @Nullable
    private static IntegerProperty ageOf(BlockState s) {
        if (s.getBlock() instanceof CropBlock crop) {
            for (Property<?> p : s.getProperties()) if (p instanceof IntegerProperty ip && p.getName().equals("age")) return ip;
        }
        for (Property<?> p : s.getProperties()) {
            if (p instanceof IntegerProperty ip && p.getName().equals("age")) return ip;
        }
        return null;
    }

    /** Past full speed (tier 3): extra growth tries, like extra random ticks. */
    private void bonus(ServerLevel level, double extra) {
        double chance = extra * 3.0 / 4096 * 20;
        for (BlockPos p : crops) {
            if (level.random.nextDouble() < chance) {
                BlockState s = level.getBlockState(p);
                if (s.isRandomlyTicking()) s.randomTick(level, p, level.random);
            }
        }
    }

    private void drawMap(ServerLevel level) {
        java.util.Arrays.fill(map, 0);
        boolean frost = air < GreenhouseConfig.GROW_FROM.get();
        for (int i = 0; i < beds.size() && i < MAP; i++) {
            BlockPos p = beds.get(i);
            BlockState s = level.getBlockState(p);
            BlockState below = level.getBlockState(p.below());
            boolean dry = below.getBlock() instanceof FarmBlock && below.getValue(BlockStateProperties.MOISTURE) == 0;
            int v;
            if (!s.is(GreenhouseZones.CROPS)) {
                v = dry ? BED_DRY : BED_EMPTY;
            } else {
                IntegerProperty age = ageOf(s);
                boolean ripe = s.getBlock() instanceof CropBlock crop ? crop.isMaxAge(s)
                        : age != null && s.getValue(age) >= age.getPossibleValues().stream().mapToInt(Integer::intValue).max().orElse(0);
                v = frost ? BED_FROST : ripe ? BED_RIPE : dry ? BED_DRY : BED_GROWING;
            }
            map[i] = v;
        }
    }

    private int flags() {
        if (!room.exists()) return 0;
        int f = FLAG_ROOM;
        if (!Double.isNaN(air)) {
            if (air < GreenhouseConfig.FROST.get()) f |= FLAG_FROST;
            else if (air < GreenhouseConfig.GROW_FROM.get()) f |= FLAG_COLD;
        }
        if (light < 0.3) f |= FLAG_DARK;
        if (!Double.isNaN(humidity)) {
            if (humidity < GreenhouseConfig.DRY_FROM.get() - 10) f |= FLAG_DRY;
            else if (humidity > GreenhouseConfig.WET_FROM.get() + 5) f |= FLAG_WET;
        }
        return f;
    }

    // ------------------------------------------------------------------ the player

    public void open(ServerPlayer player) {
        player.openMenu(this, buf -> buf.writeBlockPos(worldPosition));
    }

    @Override
    public Component getDisplayName() {
        return Component.translatable("container.frostescalation.greenhouse");
    }

    @Nullable
    @Override
    public AbstractContainerMenu createMenu(int id, Inventory inventory, Player player) {
        return new ClimateMenu(id, inventory, worldPosition, data);
    }

    public static List<UpgradeCost> costFor(int tier) {
        if (tier >= 3) return List.of();
        return UpgradeCost.of(tier == 1 ? GreenhouseConfig.UPGRADE_T2.get() : GreenhouseConfig.UPGRADE_T3.get());
    }

    void upgrade(ServerPlayer player) {
        List<UpgradeCost> costs = costFor(tier);
        if (costs.isEmpty()) return;
        if (!UpgradeCost.canPay(player, costs)) {
            player.displayClientMessage(Component.translatable("message.frostescalation.furnace.upgrade_missing").withStyle(ChatFormatting.RED), true);
            return;
        }
        UpgradeCost.pay(player, costs);
        tier++;
        scanTimer = 0;
        setChanged();
        if (level instanceof ServerLevel server) server.playSound(null, worldPosition, SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.BLOCKS, 1f, 1f);
        player.displayClientMessage(Component.translatable("message.frostescalation.greenhouse.upgraded", tier).withStyle(ChatFormatting.GREEN), true);
    }

    public int tier() {
        return tier;
    }

    public void setTier(int t) {
        tier = Math.max(1, Math.min(3, t));
        scanTimer = 0;
        setChanged();
    }

    /** For the test command. */
    /** One value of the window's data (flags = 1, air x10 = 2, conditions = D_CONDITIONS): for the base control panel. */
    public int info(int index) {
        return data.get(index);
    }

    public String summary() {
        return String.format(java.util.Locale.ROOT, "tier %d | room %d air, closure %.0f%% | air %s C, out %.1f C | light %.0f%% | humidity %.0f%% "
                        + "(water %d, humidifiers %d, sprinklers %d) | growth %.0f%% | crops %d, beds %d", tier, room.volume(), closure * 100,
                Double.isNaN(air) ? "-" : String.format(java.util.Locale.ROOT, "%.1f", air), outC, light * 100,
                Double.isNaN(humidity) ? 0 : humidity, water, humidifiers.size(), sprinklers.size(), growth * 100, crops.size(), beds.size())
                + (level == null ? "" : " | hearths: " + HearthWarmth.describe(level, airCells()));
    }

    @Override
    public void setRemoved() {
        super.setRemoved();
        if (level != null) GreenhouseZones.remove(level, worldPosition);
    }

    @Override
    public void onChunkUnloaded() {
        super.onChunkUnloaded();
        if (level != null) GreenhouseZones.remove(level, worldPosition);
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.putInt("Tier", tier);
        if (!Double.isNaN(humidity)) tag.putDouble("Humidity", humidity);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        tier = Math.max(1, Math.min(3, tag.contains("Tier") ? tag.getInt("Tier") : 1));
        humidity = tag.contains("Humidity") ? tag.getDouble("Humidity") : Double.NaN;
    }

    @Override
    protected void collectImplicitComponents(DataComponentMap.Builder components) {
        super.collectImplicitComponents(components);
        components.set(dev.frostbound.escalation.furnace.Furnaces.TIER.get(), tier);
    }

    @Override
    protected void applyImplicitComponents(DataComponentInput input) {
        super.applyImplicitComponents(input);
        tier = Math.max(1, Math.min(3, input.getOrDefault(dev.frostbound.escalation.furnace.Furnaces.TIER.get(), 1)));
    }

    @Override
    public void removeComponentsFromTag(CompoundTag tag) {
        tag.remove("Tier");
    }
}
