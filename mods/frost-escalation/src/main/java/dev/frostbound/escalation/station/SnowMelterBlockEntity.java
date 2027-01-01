package dev.frostbound.escalation.station;

import java.util.Locale;
import java.util.OptionalDouble;

import javax.annotation.Nullable;

import dev.frostbound.escalation.furnace.FurnaceRooms;
import dev.frostbound.escalation.furnace.OutsideTemperature;
import dev.frostbound.escalation.heating.FormedMachine;
import dev.frostbound.escalation.heating.MachineHeartBlock;
import dev.frostbound.escalation.heating.Multiblock;
import dev.frostbound.escalation.world.WorldDays;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Containers;
import net.minecraft.world.MenuProvider;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.FluidUtil;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;
import net.neoforged.neoforge.items.wrapper.RangedWrapper;

/**
 * The snow melter: a copper vat over a firebox. Snow and ice in the hopper (from the slot, a hopper or a chute above,
 * or caught from the sky while it snows) melt into water as long as the vat is above 0 C. The vat warms over a burning
 * firebox, or to the air of the heated room it stands in; below 0 C the water in it freezes and cannot be drawn.
 */
public class SnowMelterBlockEntity extends BlockEntity implements MenuProvider, FormedMachine {
    public static final int SLOT_FUEL = 0, SLOT_SNOW = 1, SLOT_BUCKET_IN = 2, SLOT_BUCKET_OUT = 3, SLOTS = 4;
    public static final int FLAG_LIT = 1, FLAG_FROZEN = 2, FLAG_NO_SNOW = 4, FLAG_FULL = 8, FLAG_ROOM = 16, FLAG_COLLECT = 32,
            FLAG_WORKING = 64;
    public static final int D_FLAGS = 0, D_BURN = 1, D_TEMP = 2, D_SNOW = 3, D_WATER = 4, D_RATE = 5, D_OUT = 6, D_TANK = 7, DATA_COUNT = 8;

    private final ItemStackHandler items = new ItemStackHandler(SLOTS) {
        @Override
        public boolean isItemValid(int slot, ItemStack stack) {
            return switch (slot) {
                case SLOT_FUEL -> stack.getBurnTime(RecipeType.SMELTING) > 0 && StationConfig.yield(stack.getItem()) == 0;
                case SLOT_SNOW -> StationConfig.yield(stack.getItem()) > 0;
                case SLOT_BUCKET_IN -> FluidUtil.getFluidHandler(stack.copyWithCount(1)).isPresent();
                default -> false;
            };
        }

        @Override
        protected void onContentsChanged(int slot) {
            setChanged();
        }
    };
    private final FluidTank tank = new FluidTank(16000, f -> f.is(Fluids.WATER)) {
        @Override
        protected void onContentsChanged() {
            setChanged();
        }
    };
    /** What pipes and buckets see: water can only be taken, and not while it is frozen. */
    private final IFluidHandler output = new IFluidHandler() {
        @Override
        public int getTanks() {
            return 1;
        }

        @Override
        public FluidStack getFluidInTank(int t) {
            return tank.getFluid();
        }

        @Override
        public int getTankCapacity(int t) {
            return tank.getCapacity();
        }

        @Override
        public boolean isFluidValid(int t, FluidStack stack) {
            return false;
        }

        @Override
        public int fill(FluidStack resource, FluidAction action) {
            return 0;
        }

        @Override
        public FluidStack drain(FluidStack resource, FluidAction action) {
            return frozen() ? FluidStack.EMPTY : tank.drain(resource, action);
        }

        @Override
        public FluidStack drain(int max, FluidAction action) {
            return frozen() ? FluidStack.EMPTY : tank.drain(max, action);
        }
    };
    private final IItemHandler fuelSide = new RangedWrapper(items, SLOT_FUEL, SLOT_FUEL + 1);
    private final IItemHandler snowSide = new RangedWrapper(items, SLOT_SNOW, SLOT_SNOW + 1);

    private int burnLeft, burnTotal, ticks;
    private double temp = Double.NaN, snow, rate, outC;
    private int flags;
    // client copies for the renderer and particles
    private float clientWater, clientSnow;
    private boolean clientWorking;
    private int lastSentWater = -1, lastSentSnow = -1, lastSentFlags = -1;

    private final ContainerData data = new ContainerData() {
        @Override
        public int get(int i) {
            return switch (i) {
                case D_FLAGS -> flags;
                case D_BURN -> burnTotal <= 0 ? 0 : burnLeft * 1000 / burnTotal;
                case D_TEMP -> Double.isNaN(temp) ? 0 : (int) Math.round(temp * 10);
                case D_SNOW -> (int) Math.round(snow * 1000 / Math.max(1, StationConfig.MELTER_SNOW.get()));
                case D_WATER -> Math.min(Short.MAX_VALUE, tank.getFluidAmount());
                case D_RATE -> (int) Math.round(rate * 10);
                case D_OUT -> (int) Math.round(outC * 10);
                case D_TANK -> Math.min(Short.MAX_VALUE, tank.getCapacity());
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

    public SnowMelterBlockEntity(BlockPos pos, BlockState state) {
        super(Stations.MELTER_BE.get(), pos, state);
    }

    // ------------------------------------------------------------------ ticking

    public static void serverTick(Level level, BlockPos pos, BlockState state, SnowMelterBlockEntity be) {
        if (!state.getValue(MachineHeartBlock.FORMED)) return;
        if (be.burnLeft > 0) be.burnLeft--;
        if (++be.ticks % 20 == 0) be.step((ServerLevel) level, state);
    }

    private Direction facing() {
        return getBlockState().getValue(MachineHeartBlock.FACING);
    }

    private void step(ServerLevel level, BlockState state) {
        tank.setCapacity(StationConfig.MELTER_TANK.get());
        int snowCap = StationConfig.MELTER_SNOW.get();
        Direction facing = facing();
        BlockPos top = Multiblock.toWorld(worldPosition, facing, new BlockPos(0, 2, 1));
        outC = OutsideTemperature.at(level, top.above());
        OptionalDouble room = FurnaceRooms.celsiusAt(level, worldPosition.relative(facing));
        double ambient = room.isPresent() ? Math.max(room.getAsDouble(), outC) : outC;

        // snow: from the slot, and from the sky while it snows on the open hopper
        boolean collecting = false;
        if (level.isRaining() && level.canSeeSky(top.above())
                && level.getBiome(top).value().getPrecipitationAt(top) == Biome.Precipitation.SNOW) {
            boolean blizzard = WorldDays.get(level.getServer()).blizzardActive();
            snow = Math.min(snowCap, snow + (blizzard ? StationConfig.MELTER_COLLECT_BLIZZARD.get() : StationConfig.MELTER_COLLECT.get()));
            collecting = true;
        }
        ItemStack in = items.getStackInSlot(SLOT_SNOW);
        int y;
        while (!in.isEmpty() && (y = StationConfig.yield(in.getItem())) > 0 && snow + y <= snowCap) {
            snow += y;
            in.shrink(1);
            items.setStackInSlot(SLOT_SNOW, in);
        }

        // fire: only lit when there is something to melt, so no fuel burns for nothing
        boolean wantHeat = snow > 0.5 && tank.getFluidAmount() < tank.getCapacity();
        if (burnLeft <= 0 && wantHeat) {
            ItemStack fuel = items.getStackInSlot(SLOT_FUEL);
            int time = fuel.isEmpty() ? 0 : fuel.getBurnTime(RecipeType.SMELTING);
            if (time > 0) {
                burnLeft = burnTotal = time;
                ItemStack rest = fuel.getCraftingRemainingItem();
                fuel.shrink(1);
                items.setStackInSlot(SLOT_FUEL, fuel.isEmpty() && !rest.isEmpty() ? rest : fuel);
            }
        }
        boolean lit = burnLeft > 0;
        double target = lit ? Math.max(StationConfig.MELTER_FIRE.get(), ambient) : ambient;
        // a fire heats the vat in seconds; a vat of water cools slowly (about half a minute from hot to freezing)
        temp = Double.isNaN(temp) ? ambient : temp + (target - temp) * (target > temp ? 0.15 : 0.04);

        // melting
        rate = 0;
        if (temp > 0 && snow > 0) {
            double fire = StationConfig.MELTER_FIRE.get();
            double can = StationConfig.MELTER_RATE.get() * Math.min(1.0, temp / fire);
            double melt = Math.min(can, Math.min(snow, tank.getCapacity() - tank.getFluidAmount()));
            int water = (int) Math.floor(melt);
            if (water > 0) {
                tank.fill(new FluidStack(Fluids.WATER, water), IFluidHandler.FluidAction.EXECUTE);
                snow -= water;
                rate = water;
            }
        }
        boolean frozen = temp < 0 && tank.getFluidAmount() > 0;

        // buckets and other containers in the bucket slot
        if (!frozen) fillContainer();

        int f = 0;
        if (lit) f |= FLAG_LIT;
        if (frozen) f |= FLAG_FROZEN;
        if (snow < 1 && items.getStackInSlot(SLOT_SNOW).isEmpty()) f |= FLAG_NO_SNOW;
        if (tank.getFluidAmount() >= tank.getCapacity()) f |= FLAG_FULL;
        if (room.isPresent() && !lit) f |= FLAG_ROOM;
        if (collecting) f |= FLAG_COLLECT;
        if (rate > 0) f |= FLAG_WORKING;
        flags = f;
        if (state.getValue(MachineHeartBlock.LIT) != lit) level.setBlock(worldPosition, state.setValue(MachineHeartBlock.LIT, lit), Block.UPDATE_ALL);
        syncIfChanged(level);
        setChanged();
    }

    private void fillContainer() {
        ItemStack in = items.getStackInSlot(SLOT_BUCKET_IN);
        if (in.isEmpty() || tank.isEmpty()) return;
        var result = FluidUtil.tryFillContainer(in.copyWithCount(1), tank, tank.getFluidAmount(), null, false);
        if (!result.isSuccess()) return;
        ItemStack filled = result.getResult();
        ItemStack out = items.getStackInSlot(SLOT_BUCKET_OUT);
        if (!out.isEmpty() && !(ItemStack.isSameItemSameComponents(out, filled) && out.getCount() < out.getMaxStackSize())) return;
        FluidUtil.tryFillContainer(in.copyWithCount(1), tank, tank.getFluidAmount(), null, true);
        in.shrink(1);
        items.setStackInSlot(SLOT_BUCKET_IN, in);
        if (out.isEmpty()) items.setStackInSlot(SLOT_BUCKET_OUT, filled);
        else out.grow(1);
    }

    /** The renderer shows the water in the sight glass and the snow in the bowl: send them when they changed enough. */
    private void syncIfChanged(ServerLevel level) {
        int water = tank.getFluidAmount() * 32 / Math.max(1, tank.getCapacity());
        int snowLevel = (int) (snow * 32 / Math.max(1, StationConfig.MELTER_SNOW.get()));
        int working = flags & FLAG_WORKING;
        if (water != lastSentWater || snowLevel != lastSentSnow || working != lastSentFlags) {
            lastSentWater = water;
            lastSentSnow = snowLevel;
            lastSentFlags = working;
            level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
        }
    }

    // ------------------------------------------------------------------ the machine

    public int info(int index) {
        return data.get(index);
    }

    public boolean frozen() {
        return (flags & FLAG_FROZEN) != 0;
    }

    public IFluidHandler output() {
        return output;
    }

    public IItemHandler items() {
        return items;
    }

    public IItemHandler fuelSide() {
        return fuelSide;
    }

    public IItemHandler snowSide() {
        return snowSide;
    }

    public float clientWater() {
        return clientWater;
    }

    public float clientSnow() {
        return clientSnow;
    }

    public boolean clientWorking() {
        return clientWorking;
    }

    @Override
    public void open(ServerPlayer player) {
        player.openMenu(this, buf -> buf.writeBlockPos(worldPosition));
    }

    @Override
    public void dropContents(Level level, BlockPos pos) {
        for (int i = 0; i < SLOTS; i++) Containers.dropItemStack(level, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, items.getStackInSlot(i));
        for (int i = 0; i < SLOTS; i++) items.setStackInSlot(i, ItemStack.EMPTY);
    }

    public String summary() {
        return String.format(Locale.ROOT, "vat %.1f C, out %.1f C | snow %.0f mB | water %d/%d mB | melting %.0f mB/s | flags %d | burn %d",
                Double.isNaN(temp) ? 0 : temp, outC, snow, tank.getFluidAmount(), tank.getCapacity(), rate, flags, burnLeft);
    }

    /** For tests: fill the hopper with snow. */
    public void addSnow(double mb) {
        snow = Math.min(StationConfig.MELTER_SNOW.get(), snow + mb);
        setChanged();
    }

    @Override
    public Component getDisplayName() {
        return Component.translatable("container.frostescalation.snow_melter");
    }

    @Nullable
    @Override
    public AbstractContainerMenu createMenu(int id, Inventory inventory, Player player) {
        return new SnowMelterMenu(id, inventory, worldPosition, items, data);
    }

    /** The whole formed machine, for the renderer's culling. */
    @Override
    public AABB renderBox() {
        return new AABB(worldPosition).inflate(2, 0, 3).expandTowards(0, 4, 0);
    }

    // ------------------------------------------------------------------ saving and syncing

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.put("Items", items.serializeNBT(registries));
        tag.put("Tank", tank.writeToNBT(registries, new CompoundTag()));
        tag.putInt("Burn", burnLeft);
        tag.putInt("BurnTotal", burnTotal);
        tag.putDouble("Snow", snow);
        if (!Double.isNaN(temp)) tag.putDouble("Temp", temp);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        if (tag.contains("Items")) items.deserializeNBT(registries, tag.getCompound("Items"));
        if (tag.contains("Tank")) tank.readFromNBT(registries, tag.getCompound("Tank"));
        burnLeft = tag.getInt("Burn");
        burnTotal = tag.getInt("BurnTotal");
        snow = tag.getDouble("Snow");
        if (tag.contains("Temp")) temp = tag.getDouble("Temp");
        if (tag.contains("CWater")) {
            clientWater = tag.getFloat("CWater");
            clientSnow = tag.getFloat("CSnow");
            clientWorking = tag.getBoolean("CWorking");
        }
    }

    @Override
    public CompoundTag getUpdateTag(HolderLookup.Provider registries) {
        CompoundTag tag = new CompoundTag();
        tag.putFloat("CWater", tank.getFluidAmount() / (float) Math.max(1, tank.getCapacity()));
        tag.putFloat("CSnow", (float) (snow / Math.max(1, StationConfig.MELTER_SNOW.get())));
        tag.putBoolean("CWorking", (flags & FLAG_WORKING) != 0);
        return tag;
    }

    @Override
    public Packet<ClientGamePacketListener> getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }
}
