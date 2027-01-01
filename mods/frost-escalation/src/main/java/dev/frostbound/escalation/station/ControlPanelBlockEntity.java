package dev.frostbound.escalation.station;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;

import javax.annotation.Nullable;

import dev.frostbound.escalation.furnace.SettlementFurnaceBlockEntity;
import dev.frostbound.escalation.greenhouse.ClimateControllerBlockEntity;
import dev.frostbound.escalation.heating.BoilerBlockEntity;
import dev.frostbound.escalation.heating.CryoCondenserBlockEntity;
import dev.frostbound.escalation.heating.FormedMachine;
import dev.frostbound.escalation.heating.HeatSourceBlockEntity;
import dev.frostbound.escalation.heating.MachineHeartBlock;
import dev.frostbound.escalation.heating.Multiblock;
import dev.frostbound.escalation.heating.RadiatorBlockEntity;
import dev.frostbound.escalation.net.MachineGhostsPayload;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.energy.EnergyStorage;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * The base control panel: while it has power, every two seconds it looks over the machines of the base in the loaded
 * chunks around it (furnaces, the boiler house and the thaw reactor, radiators, greenhouses, snow melters, the
 * weather station, the radio mast, cryo condensers) and rates each: fine, watch, trouble. The window lists them; its
 * three screens show the three groups as bars; the comparator reads how many need attention.
 */
public class ControlPanelBlockEntity extends BlockEntity implements MenuProvider, FormedMachine {
    public static final int T_FURNACE = 0, T_BOILER = 1, T_REACTOR = 2, T_RADIATOR = 3, T_GREENHOUSE = 4, T_MELTER = 5, T_WEATHER = 6,
            T_RADIO = 7, T_CONDENSER = 8, TYPES = 9;
    public static final int MAX = 32;
    public static final int D_COUNT = 0, D_ENERGY = 1, D_ALERTS = 2, D_POWERED = 3, D_ENTRIES = 4, PER = 5, DATA_COUNT = D_ENTRIES + MAX * PER;

    /** type; position; value 0..100 for the bar; extra (a temperature x10, hours...) for the tooltip; alert 0 fine, 1 watch, 2 trouble. */
    public record Entry(int type, BlockPos pos, int value, int extra, int alert) {}

    private final EnergyStorage energy = new EnergyStorage(200_000, 2_000, 0) {
        @Override
        public int receiveEnergy(int toReceive, boolean simulate) {
            int n = super.receiveEnergy(toReceive, simulate);
            if (n > 0 && !simulate) setChanged();
            return n;
        }
    };
    private final List<Entry> entries = new ArrayList<>();
    private int ticks, alerts;
    private boolean powered;
    // client: three groups of up to eight bars for the screens (value, alert), and the alarm
    private final int[] screenValues = new int[24], screenAlerts = new int[24];
    private boolean clientPowered, clientAlarm;

    private final ContainerData data = new ContainerData() {
        @Override
        public int get(int i) {
            if (i >= D_ENTRIES && i < DATA_COUNT) {
                int k = (i - D_ENTRIES) / PER, f = (i - D_ENTRIES) % PER;
                if (k >= entries.size()) return 0;
                Entry e = entries.get(k);
                return switch (f) {
                    case 0 -> e.type() | (e.alert() << 4);
                    case 1 -> (e.pos().getX() - worldPosition.getX());
                    case 2 -> (e.pos().getZ() - worldPosition.getZ());
                    case 3 -> e.value();
                    default -> e.extra();
                };
            }
            return switch (i) {
                case D_COUNT -> entries.size();
                case D_ENERGY -> (int) ((long) energy.getEnergyStored() * 100 / Math.max(1, energy.getMaxEnergyStored()));
                case D_ALERTS -> alerts;
                case D_POWERED -> powered ? 1 : 0;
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

    public ControlPanelBlockEntity(BlockPos pos, BlockState state) {
        super(Stations.PANEL_BE.get(), pos, state);
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, ControlPanelBlockEntity be) {
        if (!state.getValue(MachineHeartBlock.FORMED)) return;
        int use = StationConfig.PANEL_ENERGY.get();
        boolean was = be.powered;
        be.powered = be.energy.getEnergyStored() >= use;
        if (be.powered) be.energy.extractEnergy(use, false);
        if (be.powered != was && state.getValue(MachineHeartBlock.LIT) != be.powered) {
            level.setBlock(pos, state.setValue(MachineHeartBlock.LIT, be.powered), Block.UPDATE_ALL);
        }
        if (++be.ticks % 40 == 1) be.scan((ServerLevel) level);
    }

    private void scan(ServerLevel level) {
        int oldAlerts = alerts;
        entries.clear();
        alerts = 0;
        if (powered) {
            int r = StationConfig.PANEL_RADIUS.get();
            int c0x = (worldPosition.getX() - r) >> 4, c1x = (worldPosition.getX() + r) >> 4;
            int c0z = (worldPosition.getZ() - r) >> 4, c1z = (worldPosition.getZ() + r) >> 4;
            List<Entry> all = new ArrayList<>();
            for (int cx = c0x; cx <= c1x; cx++) {
                for (int cz = c0z; cz <= c1z; cz++) {
                    LevelChunk chunk = level.getChunkSource().getChunkNow(cx, cz);
                    if (chunk == null) continue;
                    for (BlockEntity be : chunk.getBlockEntities().values()) {
                        if (be.getBlockPos().distSqr(worldPosition) > (double) r * r) continue;
                        Entry e = rate(be);
                        if (e != null) all.add(e);
                    }
                }
            }
            // trouble first, then watch, then the nearest
            all.sort(Comparator.comparingInt((Entry e) -> -e.alert()).thenComparingDouble(e -> e.pos().distSqr(worldPosition)));
            for (Entry e : all) if (e.alert() > 0) alerts++;
            for (int i = 0; i < all.size() && i < MAX; i++) entries.add(all.get(i));
        }
        if (alerts != oldAlerts) level.updateNeighbourForOutputSignal(worldPosition, getBlockState().getBlock());
        level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
        setChanged();
    }

    private static int tempBar(double c) {
        return (int) Math.round(Math.max(0, Math.min(1, (c + 20) / 45.0)) * 100);
    }

    @Nullable
    private static Entry rate(BlockEntity be) {
        BlockPos p = be.getBlockPos();
        if (be instanceof SettlementFurnaceBlockEntity f) {
            if (!f.hasRoom()) return new Entry(T_FURNACE, p, 0, Short.MIN_VALUE, 2);
            double c = f.roomCelsius();
            boolean fuel = false;
            for (int i = 0; i < f.fuelHandler().getSlots(); i++) fuel |= !f.fuelHandler().getStackInSlot(i).isEmpty();
            int alert = c < 5 ? 2 : (c < 15 || !fuel) ? 1 : 0;
            return new Entry(T_FURNACE, p, tempBar(c), (int) Math.round(c * 10), alert);
        }
        if (be instanceof HeatSourceBlockEntity h) {
            if (!h.formed()) return null;
            int flags = h.info(HeatSourceBlockEntity.D_FLAGS), core = h.info(HeatSourceBlockEntity.D_CORE);
            int alert = (flags & (HeatSourceBlockEntity.FLAG_NO_POWER | HeatSourceBlockEntity.FLAG_NO_DRAFT | HeatSourceBlockEntity.FLAG_DRY)) != 0 ? 2
                    : (core < 15 || (flags & (HeatSourceBlockEntity.FLAG_TOO_LONG | HeatSourceBlockEntity.FLAG_TOO_MANY)) != 0) ? 1 : 0;
            return new Entry(h instanceof BoilerBlockEntity ? T_BOILER : T_REACTOR, p, Math.max(0, Math.min(100, core)),
                    h.info(HeatSourceBlockEntity.D_LOAD), alert);
        }
        if (be instanceof RadiatorBlockEntity rad) {
            double c = rad.roomCelsius();
            if (Double.isNaN(c)) return new Entry(T_RADIATOR, p, 0, Short.MIN_VALUE, 1);
            return new Entry(T_RADIATOR, p, tempBar(c), (int) Math.round(c * 10), c < 5 ? 2 : c < 15 ? 1 : 0);
        }
        if (be instanceof ClimateControllerBlockEntity g) {
            int flags = g.info(1);
            int alert = (flags & ClimateControllerBlockEntity.FLAG_ROOM) == 0 || (flags & ClimateControllerBlockEntity.FLAG_FROST) != 0 ? 2
                    : (flags & (ClimateControllerBlockEntity.FLAG_COLD | ClimateControllerBlockEntity.FLAG_DARK | ClimateControllerBlockEntity.FLAG_DRY
                    | ClimateControllerBlockEntity.FLAG_WET)) != 0 ? 1 : 0;
            return new Entry(T_GREENHOUSE, p, Math.max(0, Math.min(100, g.info(ClimateControllerBlockEntity.D_CONDITIONS))), g.info(2), alert);
        }
        if (be instanceof SnowMelterBlockEntity m) {
            if (!m.getBlockState().getValue(MachineHeartBlock.FORMED)) return null;
            int tank = Math.max(1, m.info(SnowMelterBlockEntity.D_TANK));
            int flags = m.info(SnowMelterBlockEntity.D_FLAGS);
            int alert = (flags & SnowMelterBlockEntity.FLAG_FROZEN) != 0 ? 2 : (flags & SnowMelterBlockEntity.FLAG_NO_SNOW) != 0 ? 1 : 0;
            return new Entry(T_MELTER, p, m.info(SnowMelterBlockEntity.D_WATER) * 100 / tank, m.info(SnowMelterBlockEntity.D_TEMP), alert);
        }
        if (be instanceof WeatherStationBlockEntity w) {
            if (!w.getBlockState().getValue(MachineHeartBlock.FORMED)) return null;
            int flags = w.info(WeatherStationBlockEntity.D_FLAGS);
            int to = w.info(WeatherStationBlockEntity.D_TO_BLIZZARD);
            int alert = (flags & (WeatherForecast.F_BLIZZARD | WeatherForecast.F_NIGHT)) != 0 ? 2 : w.signal() > 0 ? 1 : 0;
            int hours = to < 0 ? 24 : Math.min(24, to / 10);
            return new Entry(T_WEATHER, p, 100 - hours * 100 / 24, to, alert);
        }
        if (be instanceof RadioBlockEntity radio) {
            if (!radio.getBlockState().getValue(MachineHeartBlock.FORMED)) return null;
            int flags = radio.info(RadioBlockEntity.D_FLAGS);
            int range = radio.info(RadioBlockEntity.D_RANGE) * 16;
            return new Entry(T_RADIO, p, Math.min(100, range * 100 / 2304), radio.info(RadioBlockEntity.D_CARAVAN),
                    (flags & RadioBlockEntity.FLAG_NO_ANTENNA) != 0 ? 2 : 0);
        }
        if (be instanceof CryoCondenserBlockEntity k) {
            int cap = Math.max(1, k.tank().getCapacity());
            int fill = k.tank().getFluidAmount() * 100 / cap;
            return new Entry(T_CONDENSER, p, fill, k.energy().getEnergyStored() > 0 ? 1 : 0, k.energy().getEnergyStored() <= 0 ? 1 : 0);
        }
        return null;
    }

    /** Which screen a machine belongs to: 0 heat, 1 food and water, 2 weather and radio. */
    public static int group(int type) {
        return switch (type) {
            case T_FURNACE, T_BOILER, T_REACTOR, T_RADIATOR -> 0;
            case T_GREENHOUSE, T_MELTER, T_CONDENSER -> 1;
            default -> 2;
        };
    }

    public int alerts() {
        return alerts;
    }

    public EnergyStorage energy() {
        return energy;
    }

    /** Button i: show where entry i stands (a ghost of its block for ten seconds). */
    public void highlight(ServerPlayer player, int index) {
        if (index < 0 || index >= entries.size() || level == null) return;
        BlockPos pos = entries.get(index).pos();
        Block block = level.getBlockState(pos).getBlock();
        PacketDistributor.sendToPlayer(player, MachineGhostsPayload.of(List.of(new Multiblock.Problem(pos, block)), 200));
    }

    public int[] screenValues() {
        return screenValues;
    }

    public int[] screenAlerts() {
        return screenAlerts;
    }

    public boolean clientPowered() {
        return clientPowered;
    }

    public boolean clientAlarm() {
        return clientAlarm;
    }

    public String summary() {
        StringBuilder b = new StringBuilder(String.format(Locale.ROOT, "energy %d, powered %b, alerts %d, %d machines:",
                energy.getEnergyStored(), powered, alerts, entries.size()));
        for (Entry e : entries) b.append(String.format(Locale.ROOT, " [t%d %d%% a%d]", e.type(), e.value(), e.alert()));
        return b.toString();
    }

    @Override
    public void open(ServerPlayer player) {
        if (level instanceof ServerLevel server) scan(server);
        player.openMenu(this, buf -> buf.writeBlockPos(worldPosition));
    }

    @Override
    public Component getDisplayName() {
        return Component.translatable("container.frostescalation.control_panel");
    }

    @Nullable
    @Override
    public AbstractContainerMenu createMenu(int id, Inventory inventory, Player player) {
        return new ControlMenu(id, inventory, worldPosition, data);
    }

    @Override
    public AABB renderBox() {
        return new AABB(worldPosition).inflate(2, 0, 1).expandTowards(0, 2, 0);
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.put("Energy", energy.serializeNBT(registries));
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        if (tag.contains("Energy")) energy.deserializeNBT(registries, tag.get("Energy"));
        if (tag.contains("CValues")) {
            int[] v = tag.getIntArray("CValues"), a = tag.getIntArray("CAlerts");
            System.arraycopy(v, 0, screenValues, 0, Math.min(v.length, 24));
            System.arraycopy(a, 0, screenAlerts, 0, Math.min(a.length, 24));
            clientPowered = tag.getBoolean("CPowered");
            clientAlarm = tag.getBoolean("CAlarm");
        }
    }

    /** What the screens draw: per group the first eight machines (bar and colour). */
    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        CompoundTag tag = new CompoundTag();
        int[] v = new int[24], a = new int[24], n = new int[3];
        java.util.Arrays.fill(a, -1);
        for (Entry e : entries) {
            int g = group(e.type());
            if (n[g] >= 8) continue;
            v[g * 8 + n[g]] = e.value();
            a[g * 8 + n[g]] = e.alert();
            n[g]++;
        }
        tag.putIntArray("CValues", v);
        tag.putIntArray("CAlerts", a);
        tag.putBoolean("CPowered", powered);
        tag.putBoolean("CAlarm", alerts > 0);
        return tag;
    }

    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }
}
