package dev.frostbound.escalation.heating;

import dev.frostbound.escalation.furnace.OutsideTemperature;
import dev.frostbound.escalation.underfrost.UnderfrostFluids;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.energy.IEnergyStorage;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;

/** The working part of the cryo condenser: energy in, nitrogen out, as fast as the cold allows. */
public class CryoCondenserBlockEntity extends BlockEntity {
    private final ReactorBlockEntity.Buffer energy = new ReactorBlockEntity.Buffer(400_000);
    private final FluidTank tank = new FluidTank(8000, s -> s.getFluid().isSame(UnderfrostFluids.SOURCE.get())) {
        @Override
        protected void onContentsChanged() {
            setChanged();
        }
    };
    private int ticks;
    private double outC, rate;

    public CryoCondenserBlockEntity(BlockPos pos, BlockState state) {
        super(Heating.CONDENSER_BE.get(), pos, state);
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, CryoCondenserBlockEntity be) {
        if (++be.ticks % 20 == 0) be.step((ServerLevel) level, state);
    }

    /** Share of full speed at this outside temperature, 0..1. */
    public static double coldFactor(double celsius) {
        double start = HeatingConfig.CONDENSER_START.get(), full = HeatingConfig.CONDENSER_FULL.get();
        if (start <= full) return celsius <= full ? 1 : 0;
        return Math.max(0, Math.min(1, (start - celsius) / (start - full)));
    }

    private void step(ServerLevel level, BlockState state) {
        tank.setCapacity(HeatingConfig.CONDENSER_TANK.get());
        outC = OutsideTemperature.at(level, worldPosition.above());
        double f = coldFactor(outC);
        int cost = HeatingConfig.CONDENSER_FE.get() * 20;
        int room = tank.getCapacity() - tank.getFluidAmount();
        rate = 0;
        if (f > 0 && room > 0 && energy.getEnergyStored() >= cost) {
            int made = (int) Math.min(room, Math.round(HeatingConfig.CONDENSER_RATE.get() * f));
            if (made > 0) {
                energy.take(cost);
                tank.fill(new FluidStack(UnderfrostFluids.SOURCE.get(), made), IFluidHandler.FluidAction.EXECUTE);
                rate = made;
            }
        }
        push(level);
        boolean active = rate > 0;
        if (state.getValue(CryoCondenserBlock.ACTIVE) != active) level.setBlock(worldPosition, state.setValue(CryoCondenserBlock.ACTIVE, active), Block.UPDATE_ALL);
        setChanged();
    }

    /** Hands the nitrogen to whatever tank or pipe touches it. */
    private void push(ServerLevel level) {
        for (Direction d : Direction.values()) {
            if (tank.isEmpty()) return;
            IFluidHandler next = level.getCapability(Capabilities.FluidHandler.BLOCK, worldPosition.relative(d), d.getOpposite());
            if (next == null) continue;
            FluidStack offer = tank.drain(1000, IFluidHandler.FluidAction.SIMULATE);
            int took = next.fill(offer, IFluidHandler.FluidAction.EXECUTE);
            if (took > 0) tank.drain(took, IFluidHandler.FluidAction.EXECUTE);
        }
    }

    public IEnergyStorage energy() {
        return energy;
    }

    public FluidTank tank() {
        return tank;
    }

    Component status() {
        long c = Math.round(outC);
        MutableComponent line = Component.literal((c > 0 ? "+" : c < 0 ? "−" : "") + Math.abs(c) + " °C").withStyle(ChatFormatting.AQUA);
        line.append(Component.literal("  ·  ").withStyle(ChatFormatting.DARK_GRAY));
        if (rate > 0) {
            line.append(Component.translatable("message.frostescalation.condenser.rate", Math.round(rate)).withStyle(ChatFormatting.WHITE));
        } else if (coldFactor(outC) <= 0) {
            line.append(Component.translatable("message.frostescalation.condenser.warm").withStyle(ChatFormatting.GOLD));
        } else if (energy.getEnergyStored() < HeatingConfig.CONDENSER_FE.get() * 20) {
            line.append(Component.translatable("message.frostescalation.condenser.no_power").withStyle(ChatFormatting.RED));
        } else {
            line.append(Component.translatable("message.frostescalation.condenser.full").withStyle(ChatFormatting.GRAY));
        }
        line.append(Component.literal("  ·  " + tank.getFluidAmount() + " mB").withStyle(ChatFormatting.DARK_GRAY));
        return line;
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.putInt("Energy", energy.getEnergyStored());
        tag.put("Tank", tank.writeToNBT(registries, new CompoundTag()));
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        energy.set(tag.getInt("Energy"));
        if (tag.contains("Tank")) tank.readFromNBT(registries, tag.getCompound("Tank"));
    }
}
