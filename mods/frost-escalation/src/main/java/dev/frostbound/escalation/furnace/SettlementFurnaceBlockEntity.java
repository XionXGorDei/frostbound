package dev.frostbound.escalation.furnace;

import java.util.ArrayList;
import java.util.List;

import javax.annotation.Nullable;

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
import net.minecraft.world.Containers;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;

/**
 * The working part of the furnace, kept in the heart. Each second: take fuel, heat the firebox up or let it cool,
 * and move the air of the room towards the temperature its walls and the fire allow:
 * <pre>
 *   T_eq = T_out + P / UA,   T(t + 1 s) = T_eq + (T - T_eq) * exp(-UA / C)
 * </pre>
 * UA is the heat loss of the room (HeatRoom), C its heat capacity, P the fire: the most the tier gives while the room
 * is colder than the target, then only as much as leaks out. Fuel burns in proportion to P.
 */
public class SettlementFurnaceBlockEntity extends BlockEntity implements MenuProvider {
    public static final int DATA_COUNT = 18;
    public static final int NO_ROOM = Short.MIN_VALUE;
    static final int FLAG_ROOM = 1, FLAG_NO_DRAFT = 2, FLAG_CAPPED = 4, FLAG_LIT = 8;

    private final ItemStackHandler fuel = new ItemStackHandler(3) {
        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return stack.getBurnTime(RecipeType.SMELTING) > 0;
        }

        @Override
        protected void onContentsChanged(int slot) {
            setChanged();
        }
    };

    private int tier = 1;
    private int burnTime;
    private int burnTotal;
    private double burnDebt;
    private double core;
    private double roomC = Double.NaN;
    private double outC;
    private double power;
    /** Heat the room loses at the target temperature, as percent of the tier's full power: all of it, and through gaps. */
    private int loss, lossGaps;
    private double trendFrom = Double.NaN;
    private int trend;
    private HeatRoom room = HeatRoom.NONE;
    private boolean noDraft;
    private int scanTimer;
    private int ticks;
    private int unlitTicks;
    private boolean snowy;
    private double syncedRoomC = Double.NaN;
    /** Client copy of the biggest leaks, for the particles, and whether there is a room at all. */
    private List<HeatRoom.Leak> clientLeaks = List.of();
    private boolean clientRoom;
    private int clientMinY, clientMaxY;

    private final ContainerData data = new ContainerData() {
        @Override
        public int get(int i) {
            return switch (i) {
                case 0 -> room.exists() && !Double.isNaN(roomC) ? (int) Math.round(roomC * 10) : NO_ROOM;
                case 1 -> (int) Math.round(outC * 10);
                case 2 -> room.volume();
                case 3 -> FurnaceConfig.tierValue(FurnaceConfig.MAX_VOLUME, tier);
                case 4 -> room.leakCount();
                case 5 -> (int) Math.round(core * 100);
                case 6 -> (int) Math.round(power * 100);
                case 7 -> tier;
                case 8 -> (room.exists() ? FLAG_ROOM : 0) | (noDraft ? FLAG_NO_DRAFT : 0) | (room.capped() ? FLAG_CAPPED : 0)
                        | (burnTime > 0 ? FLAG_LIT : 0);
                case 9 -> burnTotal > 0 ? (int) Math.round(burnTime * 100.0 / burnTotal) : 0;
                case 10 -> room.kinds()[Insulation.Kind.OPEN.ordinal()];
                case 11 -> room.kinds()[Insulation.Kind.LEAKY.ordinal()];
                case 12 -> room.kinds()[Insulation.Kind.THIN.ordinal()];
                case 13 -> room.kinds()[Insulation.Kind.POOR.ordinal()];
                case 14 -> trend;
                case 15 -> FurnaceConfig.tierValue(FurnaceConfig.REACH, tier);
                case 16 -> loss;
                case 17 -> lossGaps;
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

    public SettlementFurnaceBlockEntity(BlockPos pos, BlockState state) {
        super(Furnaces.FURNACE.get(), pos, state);
    }

    // ------------------------------------------------------------------ ticking

    public static void serverTick(Level level, BlockPos pos, BlockState state, SettlementFurnaceBlockEntity be) {
        be.tickServer((ServerLevel) level, state);
    }

    public static void clientTick(Level level, BlockPos pos, BlockState state, SettlementFurnaceBlockEntity be) {
        if (state.getValue(FurnaceHeartBlock.FORMED)) dev.frostbound.escalation.client.furnace.FurnaceFx.tick(level, pos, state, be);
    }

    private void tickServer(ServerLevel level, BlockState state) {
        if (!state.getValue(FurnaceHeartBlock.FORMED)) {
            if (state.getValue(FurnaceHeartBlock.LIT)) level.setBlock(worldPosition, state.setValue(FurnaceHeartBlock.LIT, false), Block.UPDATE_ALL);
            // taken apart: neither the room nor the body warms anybody any more
            forget();
            return;
        }
        ticks++;
        if (--scanTimer <= 0) {
            boolean watched = level.getNearestPlayer(worldPosition.getX() + 0.5, worldPosition.getY() + 0.5,
                    worldPosition.getZ() + 0.5, 64, false) != null;
            scanTimer = watched ? FurnaceConfig.SCAN_INTERVAL.get() : FurnaceConfig.SCAN_INTERVAL.get() * 5;
            rescan(level, state);
        }
        if (ticks % 20 == 0) step(level, state);
    }

    /** Called by the heart right after the furnace is formed: look at the room at once. */
    void onFormed() {
        scanTimer = 0;
        ticks = 19;
    }

    private void rescan(ServerLevel level, BlockState state) {
        Direction facing = state.getValue(FurnaceHeartBlock.FACING);
        room = HeatRoom.scan(level, worldPosition, facing, FurnaceConfig.tierValue(FurnaceConfig.MAX_VOLUME, tier),
                FurnaceConfig.tierValue(FurnaceConfig.REACH, tier));
        noDraft = !draft(level, facing);
        FurnaceRooms.put(level, worldPosition, room, Double.isNaN(roomC) ? outC : roomC);
        sync(level, state);
    }

    /** Smoke needs a way out: the top of the flue (extended by more flue blocks) must see the sky. */
    private boolean draft(ServerLevel level, Direction facing) {
        BlockPos top = FurnacePattern.flueTop(worldPosition, facing);
        BlockPos.MutableBlockPos p = top.above().mutable();
        while (level.getBlockState(p).is(Furnaces.FLUE.get()) && p.getY() < level.getMaxBuildHeight()) p.move(Direction.UP);
        return p.getY() >= level.getHeight(Heightmap.Types.MOTION_BLOCKING, p.getX(), p.getZ());
    }

    private void step(ServerLevel level, BlockState state) {
        Direction facing = state.getValue(FurnaceHeartBlock.FACING);
        outC = OutsideTemperature.at(level, outsideProbe(level, facing));

        // fuel: a new piece when the last one is gone (no fire without draft)
        if (burnTime <= 0 && !noDraft) takeFuel();
        boolean lit = burnTime > 0 && !noDraft;
        double warmup = FurnaceConfig.WARMUP_SECONDS.get(), embers = FurnaceConfig.EMBER_SECONDS.get();
        core = lit ? Math.min(1, core + 1 / warmup) : Math.max(0, core - 1 / embers);

        double pMax = FurnaceConfig.tierValue(FurnaceConfig.POWER, tier);
        double available = pMax * core;
        double p;
        if (room.exists()) {
            if (Double.isNaN(roomC)) roomC = outC;
            double ua = room.ua(FurnaceWeather.openingFactors(level));
            double target = FurnaceConfig.TARGET.get();
            double atTarget = Math.max(0, target - outC) * 100 / Math.max(1, pMax);
            loss = (int) Math.min(999, Math.round(ua * atTarget));
            lossGaps = (int) Math.min(999, Math.round(Math.max(0, ua - room.walls()) * atTarget));
            double needed = ua * (roomC - outC);
            p = roomC < target ? available : Math.min(available, Math.max(0, needed));
            double cap = Math.max(1, room.capacity());
            if (ua < 1e-6) {
                roomC += p / cap;
            } else {
                double eq = outC + p / ua;
                roomC = eq + (roomC - eq) * Math.exp(-ua / cap);
            }
        } else {
            // under the open sky the heat goes into the street
            roomC = outC;
            p = available;
            loss = lossGaps = 0;
        }
        power = pMax > 0 ? p / pMax : 0;
        if (lit) {
            burnDebt += 20 * FurnaceConfig.tierDouble(FurnaceConfig.BURN_RATE, tier) * power;
            int whole = (int) burnDebt;
            burnTime -= whole;
            burnDebt -= whole;
        }
        if (burnTime < 0) burnTime = 0;

        // trend for the window: compared with five seconds ago
        if (ticks % 100 == 0 || Double.isNaN(trendFrom)) {
            double d = Double.isNaN(trendFrom) ? 0 : roomC - trendFrom;
            trend = d > 0.3 ? 1 : d < -0.3 ? -1 : 0;
            trendFrom = roomC;
        }

        // snow settles on a furnace that stays cold under the open sky
        unlitTicks = lit ? 0 : unlitTicks + 20;
        boolean snow = !lit && unlitTicks > 1200 && level.canSeeSky(FurnacePattern.flueTop(worldPosition, facing).above());

        boolean changed = snow != snowy;
        snowy = snow;
        if (state.getValue(FurnaceHeartBlock.LIT) != lit) {
            level.setBlock(worldPosition, state.setValue(FurnaceHeartBlock.LIT, lit), Block.UPDATE_ALL);
        }
        FurnaceRooms.put(level, worldPosition, room, roomC);
        AABB body = new AABB(FurnacePattern.centre(worldPosition, facing)).inflate(1);
        FurnaceRooms.heat(level, worldPosition, body, FurnaceConfig.tierDouble(FurnaceConfig.RADIANT, tier) * core,
                FurnaceConfig.tierDouble(FurnaceConfig.RADIANT_RADIUS, tier));
        setChanged();
        if (changed || Double.isNaN(syncedRoomC) || Math.abs(roomC - syncedRoomC) > 0.5) sync(level, getBlockState());
    }

    private void takeFuel() {
        for (int i = 0; i < fuel.getSlots(); i++) {
            ItemStack stack = fuel.getStackInSlot(i);
            int burn = stack.getBurnTime(RecipeType.SMELTING);
            if (stack.isEmpty() || burn <= 0) continue;
            ItemStack rest = stack.getCraftingRemainingItem();
            ItemStack left = stack.copy();
            left.shrink(1);
            fuel.setStackInSlot(i, left.isEmpty() && !rest.isEmpty() ? rest : left);
            burnTime = burnTotal = burn;
            return;
        }
    }

    /** A spot of open sky near the furnace, away from its own heat, to ask the outside temperature at. */
    private BlockPos outsideProbe(ServerLevel level, Direction facing) {
        BlockPos side = FurnacePattern.centre(worldPosition, facing).relative(facing, 8);
        return new BlockPos(side.getX(), level.getHeight(Heightmap.Types.MOTION_BLOCKING, side.getX(), side.getZ()) + 1, side.getZ());
    }

    private void sync(ServerLevel level, BlockState state) {
        syncedRoomC = roomC;
        level.sendBlockUpdated(worldPosition, state, state, Block.UPDATE_CLIENTS);
    }

    // ------------------------------------------------------------------ the player

    public void open(ServerPlayer player) {
        player.openMenu(this, buf -> buf.writeBlockPos(worldPosition));
    }

    @Override
    public Component getDisplayName() {
        return Component.translatable("container.frostescalation.settlement_furnace");
    }

    @Nullable
    @Override
    public AbstractContainerMenu createMenu(int id, Inventory inventory, Player player) {
        return new SettlementFurnaceMenu(id, inventory, worldPosition, fuel, data);
    }

    /** Pressed "upgrade" in the window. */
    void upgrade(ServerPlayer player) {
        List<UpgradeCost> costs = UpgradeCost.forTier(tier);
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
            server.playSound(null, worldPosition, SoundEvents.FIRECHARGE_USE, SoundSource.BLOCKS, 0.6f, 0.8f);
            sync(server, getBlockState());
        }
        player.displayClientMessage(Component.translatable("message.frostescalation.furnace.upgraded", tier).withStyle(ChatFormatting.GOLD), true);
    }

    public IItemHandler fuelHandler() {
        return fuel;
    }

    void dropContents(Level level, BlockPos pos) {
        for (int i = 0; i < fuel.getSlots(); i++) {
            Containers.dropItemStack(level, pos.getX(), pos.getY(), pos.getZ(), fuel.getStackInSlot(i));
            fuel.setStackInSlot(i, ItemStack.EMPTY);
        }
    }

    /** The heart is gone: its room and body no longer warm anybody. */
    void forget() {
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

    // ------------------------------------------------------------------ for commands, the renderer and the effects

    public int tier() {
        return tier;
    }

    public void setTier(int tier) {
        this.tier = Math.max(1, Math.min(3, tier));
        scanTimer = 0;
        setChanged();
        if (level instanceof ServerLevel server) sync(server, getBlockState());
    }

    public HeatRoom room() {
        return room;
    }

    public double roomCelsius() {
        return roomC;
    }

    public double outsideCelsius() {
        return outC;
    }

    public double power() {
        return power;
    }

    public boolean noDraft() {
        return noDraft;
    }

    public boolean snowy() {
        return snowy;
    }

    public boolean hasRoom() {
        return level != null && level.isClientSide ? clientRoom : room.exists();
    }

    public List<HeatRoom.Leak> clientLeaks() {
        return clientLeaks;
    }

    /** 0 at the floor of the room, 1 at its ceiling (client copy). */
    public double relativeHeight(BlockPos cell) {
        return (cell.getY() - clientMinY + 0.5) / (clientMaxY - clientMinY + 1.0);
    }

    /** The whole formed machine, for the renderer's culling. */
    public AABB renderBox() {
        return new AABB(worldPosition).inflate(2.5, 0, 2.5).expandTowards(0, 5, 0).expandTowards(0, -1.5, 0);
    }

    // ------------------------------------------------------------------ saving and syncing

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.put("Fuel", fuel.serializeNBT(registries));
        tag.putInt("Tier", tier);
        tag.putInt("BurnTime", burnTime);
        tag.putInt("BurnTotal", burnTotal);
        tag.putDouble("Core", core);
        if (!Double.isNaN(roomC)) tag.putDouble("Room", roomC);
        tag.putInt("Unlit", unlitTicks);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        if (tag.contains("Fuel")) fuel.deserializeNBT(registries, tag.getCompound("Fuel"));
        tier = Math.max(1, Math.min(3, tag.getInt("Tier")));
        burnTime = tag.getInt("BurnTime");
        burnTotal = tag.getInt("BurnTotal");
        core = tag.getDouble("Core");
        roomC = tag.contains("Room") ? tag.getDouble("Room") : Double.NaN;
        unlitTicks = tag.getInt("Unlit");
        readClient(tag);
    }

    /** What the client needs: the tier, the air, snow, and the biggest leaks for the particles. */
    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        CompoundTag tag = new CompoundTag();
        tag.putInt("Tier", tier);
        if (!Double.isNaN(roomC)) tag.putDouble("Room", roomC);
        tag.putDouble("Out", outC);
        tag.putBoolean("Snowy", snowy);
        tag.putBoolean("HasRoom", room.exists());
        tag.putInt("MinY", room.minY());
        tag.putInt("MaxY", room.maxY());
        List<HeatRoom.Leak> leaks = room.leaks();
        long[] cells = new long[leaks.size()];
        byte[] info = new byte[leaks.size()];
        for (int i = 0; i < leaks.size(); i++) {
            HeatRoom.Leak l = leaks.get(i);
            cells[i] = l.cell();
            info[i] = (byte) (l.dir().ordinal() | (l.kind().ordinal() << 3));
        }
        tag.putLongArray("LeakCells", cells);
        tag.putByteArray("LeakInfo", info);
        return tag;
    }

    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    private void readClient(CompoundTag tag) {
        if (!tag.contains("LeakCells")) return;
        outC = tag.getDouble("Out");
        snowy = tag.getBoolean("Snowy");
        clientRoom = tag.getBoolean("HasRoom");
        clientMinY = tag.getInt("MinY");
        clientMaxY = tag.getInt("MaxY");
        long[] cells = tag.getLongArray("LeakCells");
        byte[] info = tag.getByteArray("LeakInfo");
        List<HeatRoom.Leak> leaks = new ArrayList<>(cells.length);
        for (int i = 0; i < cells.length && i < info.length; i++) {
            Direction dir = Direction.values()[info[i] & 7];
            Insulation.Kind kind = Insulation.Kind.values()[(info[i] >> 3) & 7];
            leaks.add(new HeatRoom.Leak(cells[i], dir, kind, 0));
        }
        clientLeaks = List.copyOf(leaks);
    }

    @Override
    protected void collectImplicitComponents(DataComponentMap.Builder components) {
        super.collectImplicitComponents(components);
        components.set(Furnaces.TIER.get(), tier);
    }

    @Override
    protected void applyImplicitComponents(DataComponentInput input) {
        super.applyImplicitComponents(input);
        tier = Math.max(1, Math.min(3, input.getOrDefault(Furnaces.TIER.get(), 1)));
    }

    @Override
    public void removeComponentsFromTag(CompoundTag tag) {
        tag.remove("Tier");
    }
}
