package dev.frostbound.escalation.heating;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

import javax.annotation.Nullable;

import dev.frostbound.escalation.furnace.FurnaceRooms;
import dev.frostbound.escalation.furnace.HeatRoom;
import dev.frostbound.escalation.furnace.Furnaces;
import dev.frostbound.escalation.furnace.UpgradeCost;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Containers;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;

/**
 * The boiler house (furnace II): burns coal, wood, coke or liquid fuel from its tank, needs draft like the settlement
 * furnace, heats its own room and sends the rest down the heat main. Much less fuel for the same heat than furnace I.
 */
public class BoilerBlockEntity extends HeatSourceBlockEntity {
    private static List<? extends String> parsedFrom;
    private static final Map<Fluid, Integer> FLUID_FUELS = new HashMap<>();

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
    private final FluidTank tank = new FluidTank(8000, s -> fluidTicks(s.getFluid()) > 0) {
        @Override
        protected void onContentsChanged() {
            setChanged();
        }
    };
    private final RoomHeat room = new RoomHeat();
    private int burnTime, burnTotal;
    private double burnDebt, core;
    private boolean noDraft;

    public BoilerBlockEntity(BlockPos pos, BlockState state) {
        super(Heating.BOILER_BE.get(), pos, state);
    }

    /** Burn ticks per bucket of a liquid fuel (a coal is 1600), 0 if it is no fuel. */
    public static int fluidTicks(Fluid fluid) {
        List<? extends String> list = HeatingConfig.BOILER_FLUIDS.get();
        if (list != parsedFrom) {
            FLUID_FUELS.clear();
            for (String s : list) {
                int eq = s.indexOf('=');
                if (eq <= 0) continue;
                ResourceLocation id = ResourceLocation.tryParse(s.substring(0, eq).trim());
                if (id == null || !BuiltInRegistries.FLUID.containsKey(id)) continue;
                try {
                    FLUID_FUELS.put(BuiltInRegistries.FLUID.get(id), Integer.parseInt(s.substring(eq + 1).trim()));
                } catch (NumberFormatException ignored) {
                    // a broken entry is left out
                }
            }
            parsedFrom = list;
        }
        return FLUID_FUELS.getOrDefault(fluid, 0);
    }

    @Override
    public Multiblock<?> multiblock() {
        return Heating.BOILER_PATTERN;
    }

    @Override
    public List<BlockPos> outlets() {
        return Heating.BOILER_PATTERN.positionsOf(worldPosition, facing(), BoilerKind.OUTLET);
    }

    @Override
    protected int maxRadiators() {
        return HeatingConfig.tier(HeatingConfig.BOILER_RADIATORS, tier);
    }

    @Override
    protected int pipeLength() {
        return HeatingConfig.tier(HeatingConfig.BOILER_PIPE, tier);
    }

    @Override
    protected double maxPower() {
        return HeatingConfig.tier(HeatingConfig.BOILER_POWER, tier);
    }

    @Override
    protected List<UpgradeCost> upgradeCost() {
        return UpgradeCost.of(tier == 1 ? HeatingConfig.BOILER_UPGRADE_T2.get() : HeatingConfig.BOILER_UPGRADE_T3.get());
    }

    @Override
    protected void rescanOwn(ServerLevel level) {
        tank.setCapacity(HeatingConfig.BOILER_TANK.get());
        Direction f = facing();
        room.setRoom(HeatRoom.scan(level, Heating.BOILER_PATTERN.positions(worldPosition, f), worldPosition.getY() + 2,
                Heating.BOILER_PATTERN.centre(worldPosition, f), HeatingConfig.tier(HeatingConfig.BOILER_ROOM_VOLUME, tier), 16));
        noDraft = !draft(level, f);
    }

    /** The smoke needs a way out: the top of the flue (extended by more flue blocks) must see the sky. */
    private boolean draft(ServerLevel level, Direction f) {
        BlockPos.MutableBlockPos p = Multiblock.toWorld(worldPosition, f, new BlockPos(1, 6, 1)).mutable();
        while (level.getBlockState(p).is(Furnaces.FLUE.get()) && p.getY() < level.getMaxBuildHeight()) p.move(Direction.UP);
        return p.getY() >= level.getHeight(Heightmap.Types.MOTION_BLOCKING, p.getX(), p.getZ());
    }

    @Override
    protected void stepExtra(ServerLevel level) {
        if (burnTime <= 0 && !noDraft) takeFuel();
        boolean burning = burnTime > 0 && !noDraft;
        core = burning ? Math.min(1, core + 1 / 20.0) : Math.max(0, core - 1 / 30.0);
        BlockPos c = Heating.BOILER_PATTERN.centre(worldPosition, facing());
        FurnaceRooms.heat(level, worldPosition, new AABB(c).inflate(2, 1, 2), HeatingConfig.tierD(HeatingConfig.BOILER_RADIANT, tier) * core, 7);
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
        // a tenth of a bucket of liquid fuel at a time
        FluidStack in = tank.getFluid();
        int ticks = in.isEmpty() ? 0 : fluidTicks(in.getFluid());
        if (ticks > 0 && in.getAmount() >= 100) {
            tank.drain(100, IFluidHandler.FluidAction.EXECUTE);
            burnTime = burnTotal = Math.max(1, ticks / 10);
        }
    }

    @Override
    protected double available(ServerLevel level) {
        return maxPower() * core;
    }

    @Override
    protected void spend(ServerLevel level, double heat) {
        if (burnTime <= 0) return;
        double perTick = HeatingConfig.tier(HeatingConfig.BOILER_HEAT_PER_COAL, tier) / 1600.0;
        burnDebt += heat / perTick;
        int whole = (int) burnDebt;
        burnTime = Math.max(0, burnTime - whole);
        burnDebt -= whole;
    }

    @Override
    protected double core() {
        return core;
    }

    @Override
    protected boolean lit() {
        return burnTime > 0 && !noDraft;
    }

    @Override
    protected int flags() {
        return super.flags() | (noDraft ? FLAG_NO_DRAFT : 0) | (room.room().exists() ? 0 : FLAG_NO_ROOM);
    }

    @Override
    protected double ownDemand(double outC, double[] factors, double most) {
        return room.demand(outC, factors, most);
    }

    @Override
    protected void ownStep(ServerLevel level, double heat, double outC, double[] factors) {
        room.step(heat, outC, factors);
        room.publish(level, worldPosition);
    }

    /** Its own room; standing outdoors, the coldest room on its main. */
    @Override
    protected int mainAir() {
        if (room.room().exists() && !Double.isNaN(room.celsius())) return (int) Math.round(room.celsius() * 10);
        int min = Integer.MAX_VALUE;
        for (int c : chips) if (c != NO_ROOM) min = Math.min(min, c);
        return min == Integer.MAX_VALUE ? NO_ROOM : min;
    }

    @Override
    protected int mainTrend() {
        return room.room().exists() ? room.trend() : 0;
    }

    /** Extra data: 0 fuel left in the firebox %, 1 tank %. */
    @Override
    protected int extra(int i) {
        return switch (i) {
            case 0 -> burnTotal > 0 ? (int) Math.round(burnTime * 100.0 / burnTotal) : 0;
            case 1 -> tank.getCapacity() > 0 ? (int) Math.round(tank.getFluidAmount() * 100.0 / tank.getCapacity()) : 0;
            default -> 0;
        };
    }

    public IItemHandler fuelHandler() {
        return fuel;
    }

    public IFluidHandler tank() {
        return tank;
    }

    @Override
    public Component getDisplayName() {
        return Component.translatable("container.frostescalation.boiler");
    }

    @Nullable
    @Override
    public AbstractContainerMenu createMenu(int id, Inventory inventory, Player player) {
        return new BoilerMenu(id, inventory, worldPosition, fuel, data);
    }

    @Override
    public void dropContents(Level level, BlockPos pos) {
        for (int i = 0; i < fuel.getSlots(); i++) {
            Containers.dropItemStack(level, pos.getX(), pos.getY(), pos.getZ(), fuel.getStackInSlot(i));
            fuel.setStackInSlot(i, ItemStack.EMPTY);
        }
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.put("Fuel", fuel.serializeNBT(registries));
        tag.put("Tank", tank.writeToNBT(registries, new CompoundTag()));
        tag.putInt("BurnTime", burnTime);
        tag.putInt("BurnTotal", burnTotal);
        tag.putDouble("Core", core);
        if (!Double.isNaN(room.celsius())) tag.putDouble("Room", room.celsius());
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        if (tag.contains("Fuel")) fuel.deserializeNBT(registries, tag.getCompound("Fuel"));
        if (tag.contains("Tank")) tank.readFromNBT(registries, tag.getCompound("Tank"));
        burnTime = tag.getInt("BurnTime");
        burnTotal = tag.getInt("BurnTotal");
        core = tag.getDouble("Core");
        room.setCelsius(tag.contains("Room") ? tag.getDouble("Room") : Double.NaN);
    }
}
