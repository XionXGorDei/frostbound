package dev.frostbound.escalation.heating;

import java.util.ArrayList;
import java.util.List;

import dev.frostbound.escalation.furnace.FurnaceConfig;
import dev.frostbound.escalation.furnace.FurnaceRooms;
import dev.frostbound.escalation.furnace.FurnaceWeather;
import dev.frostbound.escalation.furnace.OutsideTemperature;
import dev.frostbound.escalation.furnace.UpgradeCost;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.component.DataComponentMap;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.AABB;

/**
 * A multiblock heat source on a heat main (furnace II and III). Every second it asks the radiators it reaches how much
 * heat they take, adds what the pipes lose on the way, gives all of it when it can and shares what it has when it
 * cannot ("по нужде": the coldest rooms want most), and pays for what it gave (fuel, energy).
 */
public abstract class HeatSourceBlockEntity extends BlockEntity implements MenuProvider, FormedMachine {
    public static final int CHIPS = 24;
    public static final int DATA_COUNT = 8 + CHIPS + 4;
    public static final int NO_ROOM = Short.MIN_VALUE;
    public static final int FLAG_LIT = 1, FLAG_NO_DRAFT = 2, FLAG_NO_LINKS = 4, FLAG_TOO_LONG = 8, FLAG_TOO_MANY = 16,
            FLAG_NO_ROOM = 32, FLAG_DRY = 64, FLAG_NO_POWER = 128;
    /**
     * Data slots: 0 tier, 1 flags, 2 load %, 3 fire / core %, 4 main air x10, 5 trend, 6 outside x10, 7 radiators,
     * 8..31 the radiators' rooms x10, then 32..34 machine-specific ({@link #extra}), 35 most radiators of the tier.
     */
    public static final int D_TIER = 0, D_FLAGS = 1, D_LOAD = 2, D_CORE = 3, D_AIR = 4, D_TREND = 5, D_OUT = 6, D_LINKS = 7,
            D_CHIPS = 8, D_EXTRA = 8 + CHIPS;

    protected int tier = 1;
    protected HeatNetwork.Result network = HeatNetwork.Result.EMPTY;
    protected int scanTimer;
    protected int ticks;
    protected double outC;
    /** Heat the main and rooms asked for last second, against the most this tier gives (for the gauge). */
    protected double load;
    protected final int[] chips = new int[CHIPS];

    protected final ContainerData data = new ContainerData() {
        @Override
        public int get(int i) {
            if (i >= D_CHIPS && i < D_CHIPS + CHIPS) return chips[i - D_CHIPS];
            return switch (i) {
                case D_TIER -> tier;
                case D_FLAGS -> flags();
                case D_LOAD -> (int) Math.min(999, Math.round(load * 100));
                case D_CORE -> (int) Math.round(core() * 100);
                case D_AIR -> mainAir();
                case D_TREND -> mainTrend();
                case D_OUT -> (int) Math.round(outC * 10);
                case D_LINKS -> network.links().size();
                case D_EXTRA + 3 -> maxRadiators();
                default -> i >= D_EXTRA ? extra(i - D_EXTRA) : 0;
            };
        }

        @Override
        public void set(int i, int value) {}

        @Override
        public int getCount() {
            return DATA_COUNT;
        }
    };

    protected HeatSourceBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
        java.util.Arrays.fill(chips, NO_ROOM);
    }

    public abstract Multiblock<?> multiblock();

    protected abstract int maxRadiators();

    protected abstract int pipeLength();

    protected abstract double maxPower();

    protected abstract List<UpgradeCost> upgradeCost();

    /** Heat it can give this second (it has already warmed up and taken fuel, energy, coolant). */
    protected abstract double available(ServerLevel level);

    /** It gave {@code heat} this second: pay for it. */
    protected abstract void spend(ServerLevel level, double heat);

    protected abstract double core();

    protected abstract boolean lit();

    protected int flags() {
        return (lit() ? FLAG_LIT : 0) | (network.links().isEmpty() ? FLAG_NO_LINKS : 0) | (network.tooLong() ? FLAG_TOO_LONG : 0)
                | (network.tooMany() ? FLAG_TOO_MANY : 0);
    }

    /** The big number of the window, x10 (the boiler: its own room; the reactor: the coldest room on the main). */
    protected abstract int mainAir();

    protected abstract int mainTrend();

    protected int extra(int i) {
        return 0;
    }

    /** Heat its own room takes this second (only the boiler has one), at most {@code most}. */
    protected double ownDemand(double outC, double[] factors, double most) {
        return 0;
    }

    protected void ownStep(ServerLevel level, double heat, double outC, double[] factors) {}

    protected void rescanOwn(ServerLevel level) {}

    protected void stepExtra(ServerLevel level) {}

    public Direction facing() {
        return getBlockState().getValue(MachineHeartBlock.FACING);
    }

    public boolean formed() {
        return getBlockState().getValue(MachineHeartBlock.FORMED);
    }

    @Override
    public int tier() {
        return tier;
    }

    // ------------------------------------------------------------------ ticking

    public static <T extends HeatSourceBlockEntity> void serverTick(Level level, BlockPos pos, BlockState state, T be) {
        be.tickServer((ServerLevel) level, state);
    }

    final void tickServer(ServerLevel level, BlockState state) {
        if (!state.getValue(MachineHeartBlock.FORMED)) {
            if (state.getValue(MachineHeartBlock.LIT)) level.setBlock(worldPosition, state.setValue(MachineHeartBlock.LIT, false), Block.UPDATE_ALL);
            forget();
            return;
        }
        ticks++;
        if (--scanTimer <= 0) {
            scanTimer = FurnaceConfig.SCAN_INTERVAL.get();
            network = HeatNetwork.trace(level, outlets(), pipeLength(), maxRadiators());
            rescanOwn(level);
            level.sendBlockUpdated(worldPosition, state, state, Block.UPDATE_CLIENTS);
        }
        if (ticks % 20 == 0) step(level, state);
    }

    /** World positions of its heat outlets, where the heat main starts. */
    public abstract List<BlockPos> outlets();

    @Override
    public void onFormed() {
        scanTimer = 0;
        ticks = 19;
    }

    private void step(ServerLevel level, BlockState state) {
        BlockPos c = multiblock().centre(worldPosition, facing());
        BlockPos probe = c.relative(facing(), 6);
        outC = OutsideTemperature.at(level, new BlockPos(probe.getX(),
                level.getHeight(Heightmap.Types.MOTION_BLOCKING, probe.getX(), probe.getZ()) + 1, probe.getZ()));
        stepExtra(level);
        double avail = available(level);
        double[] factors = FurnaceWeather.openingFactors(level);

        double own = ownDemand(outC, factors, avail);
        List<RadiatorBlockEntity> radiators = new ArrayList<>();
        List<Double> needs = new ArrayList<>();
        List<Double> transmits = new ArrayList<>();
        double total = own;
        java.util.Arrays.fill(chips, NO_ROOM);
        int k = 0;
        for (HeatNetwork.Link link : network.links()) {
            if (!(level.getBlockEntity(link.radiator()) instanceof RadiatorBlockEntity r)) continue;
            double t = Math.max(0.01, link.transmit());
            double need = r.wanted() / t;
            radiators.add(r);
            needs.add(need);
            transmits.add(t);
            total += need;
            if (k < CHIPS) {
                double rc = r.roomCelsius();
                chips[k++] = Double.isNaN(rc) ? NO_ROOM : (int) Math.round(rc * 10);
            }
        }
        double share = total > avail ? (total > 0 ? avail / total : 0) : 1;
        ownStep(level, own * share, outC, factors);
        for (int i = 0; i < radiators.size(); i++) radiators.get(i).receive(needs.get(i) * share * transmits.get(i));
        double given = total * share;
        spend(level, given);
        load = maxPower() > 0 ? total / maxPower() : 0;

        boolean lit = lit();
        if (state.getValue(MachineHeartBlock.LIT) != lit) level.setBlock(worldPosition, state.setValue(MachineHeartBlock.LIT, lit), Block.UPDATE_ALL);
        setChanged();
    }

    // ------------------------------------------------------------------ the player

    @Override
    public void open(ServerPlayer player) {
        player.openMenu(this, buf -> buf.writeBlockPos(worldPosition));
    }

    public List<UpgradeCost> nextCost() {
        return tier >= 3 ? List.of() : upgradeCost();
    }

    public void upgrade(ServerPlayer player) {
        List<UpgradeCost> costs = nextCost();
        if (costs.isEmpty()) return;
        if (!UpgradeCost.canPay(player, costs)) {
            player.displayClientMessage(Component.translatable("message.frostescalation.furnace.upgrade_missing").withStyle(ChatFormatting.RED), true);
            return;
        }
        UpgradeCost.pay(player, costs);
        tier++;
        scanTimer = 0;
        setChanged();
        if (level instanceof ServerLevel server) {
            server.playSound(null, worldPosition, SoundEvents.ANVIL_USE, SoundSource.BLOCKS, 0.8f, 0.9f);
            server.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
        }
        player.displayClientMessage(Component.translatable("message.frostescalation.furnace.upgraded", tier).withStyle(ChatFormatting.GOLD), true);
    }

    public void setTier(int t) {
        tier = Math.max(1, Math.min(3, t));
        scanTimer = 0;
        setChanged();
        if (level instanceof ServerLevel server) server.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
    }

    /** One value of the window's data (D_*): for the base control panel. */
    public int info(int index) {
        return data.get(index);
    }

    public HeatNetwork.Result network() {
        return network;
    }

    @Override
    public void dropContents(Level level, BlockPos pos) {}

    /** The machine is gone or taken apart: its own room and body warm nobody. */
    @Override
    public void forget() {
        if (level != null) FurnaceRooms.remove(level, worldPosition);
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

    /** The whole formed machine, for the renderer's culling. */
    @Override
    public AABB renderBox() {
        return new AABB(worldPosition).inflate(4, 0, 4).expandTowards(0, 8, 0).expandTowards(0, -1, 0);
    }

    // ------------------------------------------------------------------ saving and syncing

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.putInt("Tier", tier);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        tier = Math.max(1, Math.min(3, tag.contains("Tier") ? tag.getInt("Tier") : 1));
    }

    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        CompoundTag tag = new CompoundTag();
        tag.putInt("Tier", tier);
        return tag;
    }

    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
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
