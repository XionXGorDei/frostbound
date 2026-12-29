package dev.frostbound.escalation.heating;

import java.util.List;

import javax.annotation.Nullable;

import dev.frostbound.escalation.furnace.UpgradeCost;
import dev.frostbound.escalation.underfrost.UnderfrostFluids;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.energy.EnergyStorage;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;

/**
 * The thaw reactor (furnace III): energy in, heat out to the heat main, no fuel to carry. Its superconducting coils are
 * cooled by liquid nitrogen; dry, it gives only part of its power. The core needs a minute to warm up.
 */
public class ReactorBlockEntity extends HeatSourceBlockEntity {
    /** An energy store the reactor itself can draw from (the capability only lets energy in). */
    static final class Buffer extends EnergyStorage {
        Buffer(int capacity) {
            super(capacity, capacity, 0);
        }

        int take(int amount) {
            int t = Math.min(energy, Math.max(0, amount));
            energy -= t;
            return t;
        }

        void resize(int cap) {
            capacity = cap;
            maxReceive = cap;
            energy = Math.min(energy, cap);
        }

        void set(int value) {
            energy = Math.max(0, Math.min(capacity, value));
        }
    }

    private final Buffer energy = new Buffer(2_000_000);
    private final FluidTank nitrogen = new FluidTank(16000, s -> s.getFluid().isSame(UnderfrostFluids.SOURCE.get())) {
        @Override
        protected void onContentsChanged() {
            setChanged();
        }
    };
    private double core, nitrogenDebt;
    private boolean dry;

    public ReactorBlockEntity(BlockPos pos, BlockState state) {
        super(Heating.REACTOR_BE.get(), pos, state);
    }

    @Override
    public Multiblock<?> multiblock() {
        return Heating.REACTOR_PATTERN;
    }

    @Override
    public List<BlockPos> outlets() {
        return Heating.REACTOR_PATTERN.positionsOf(worldPosition, facing(), ReactorKind.OUTLET);
    }

    @Override
    protected int maxRadiators() {
        return HeatingConfig.tier(HeatingConfig.REACTOR_RADIATORS, tier);
    }

    @Override
    protected int pipeLength() {
        return HeatingConfig.tier(HeatingConfig.REACTOR_PIPE, tier);
    }

    @Override
    protected double maxPower() {
        return HeatingConfig.tier(HeatingConfig.REACTOR_POWER, tier);
    }

    @Override
    protected List<UpgradeCost> upgradeCost() {
        return UpgradeCost.of(tier == 1 ? HeatingConfig.REACTOR_UPGRADE_T2.get() : HeatingConfig.REACTOR_UPGRADE_T3.get());
    }

    @Override
    protected void rescanOwn(ServerLevel level) {
        energy.resize(HeatingConfig.REACTOR_ENERGY.get());
        nitrogen.setCapacity(HeatingConfig.REACTOR_TANK.get());
    }

    @Override
    protected void stepExtra(ServerLevel level) {
        boolean powered = energy.getEnergyStored() > 0;
        core = powered ? Math.min(1, core + 1.0 / HeatingConfig.REACTOR_WARMUP.get()) : Math.max(0, core - 0.1);
        dry = nitrogen.getFluidAmount() <= 0;
    }

    private double fePerSecond(double heat) {
        return heat * HeatingConfig.REACTOR_FE_PER_HEAT.get();
    }

    @Override
    protected double available(ServerLevel level) {
        double avail = maxPower() * core * (dry ? HeatingConfig.REACTOR_DRY_FACTOR.get() : 1.0);
        double fe = HeatingConfig.REACTOR_FE_PER_HEAT.get();
        return fe > 0 ? Math.min(avail, energy.getEnergyStored() / fe) : avail;
    }

    @Override
    protected void spend(ServerLevel level, double heat) {
        energy.take((int) Math.ceil(fePerSecond(heat)));
        if (!dry && maxPower() > 0) {
            nitrogenDebt += HeatingConfig.tier(HeatingConfig.REACTOR_NITROGEN, tier) * heat / maxPower();
            int whole = (int) nitrogenDebt;
            if (whole > 0) {
                nitrogen.drain(whole, IFluidHandler.FluidAction.EXECUTE);
                nitrogenDebt -= whole;
            }
        }
    }

    @Override
    protected double core() {
        return core;
    }

    @Override
    protected boolean lit() {
        return core > 0.05;
    }

    @Override
    protected int flags() {
        return super.flags() | (dry ? FLAG_DRY : 0) | (energy.getEnergyStored() <= 0 ? FLAG_NO_POWER : 0);
    }

    /** The big number of its window: the coldest room it heats. */
    @Override
    protected int mainAir() {
        int min = Integer.MAX_VALUE;
        for (int c : chips) if (c != NO_ROOM) min = Math.min(min, c);
        return min == Integer.MAX_VALUE ? NO_ROOM : min;
    }

    @Override
    protected int mainTrend() {
        return 0;
    }

    /** Extra data: 0 energy %, 1 nitrogen %. */
    @Override
    protected int extra(int i) {
        return switch (i) {
            case 0 -> (int) Math.round(energy.getEnergyStored() * 100.0 / Math.max(1, energy.getMaxEnergyStored()));
            case 1 -> (int) Math.round(nitrogen.getFluidAmount() * 100.0 / Math.max(1, nitrogen.getCapacity()));
            default -> 0;
        };
    }

    public IEnergyStorage energy() {
        return energy;
    }

    public IFluidHandler nitrogen() {
        return nitrogen;
    }

    /** For test commands: fill the buffer and the tank. */
    public void fill() {
        energy.set(energy.getMaxEnergyStored());
        nitrogen.fill(new net.neoforged.neoforge.fluids.FluidStack(UnderfrostFluids.SOURCE.get(), nitrogen.getCapacity()),
                IFluidHandler.FluidAction.EXECUTE);
    }

    @Override
    public Component getDisplayName() {
        return Component.translatable("container.frostescalation.reactor");
    }

    @Nullable
    @Override
    public AbstractContainerMenu createMenu(int id, Inventory inventory, Player player) {
        return new ReactorMenu(id, inventory, worldPosition, data);
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.putInt("Energy", energy.getEnergyStored());
        tag.put("Nitrogen", nitrogen.writeToNBT(registries, new CompoundTag()));
        tag.putDouble("Core", core);
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        energy.set(tag.getInt("Energy"));
        if (tag.contains("Nitrogen")) nitrogen.readFromNBT(registries, tag.getCompound("Nitrogen"));
        core = tag.getDouble("Core");
    }
}
