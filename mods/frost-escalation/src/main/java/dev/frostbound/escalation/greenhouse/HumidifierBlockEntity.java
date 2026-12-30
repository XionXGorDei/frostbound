package dev.frostbound.escalation.greenhouse;

import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.Fluids;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;

/** Once a second: humidifying spends water, drying collects it; working() tells the greenhouse controller. */
public class HumidifierBlockEntity extends BlockEntity {
    private final FluidTank tank = new FluidTank(8000, s -> s.getFluid().isSame(Fluids.WATER)) {
        @Override
        protected void onContentsChanged() {
            setChanged();
        }
    };
    private int ticks;

    public HumidifierBlockEntity(BlockPos pos, BlockState state) {
        super(Greenhouses.HUMIDIFIER_BE.get(), pos, state);
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, HumidifierBlockEntity be) {
        if (++be.ticks % 20 != 0) return;
        be.tank.setCapacity(GreenhouseConfig.HUMIDIFIER_TANK.get());
        int use = GreenhouseConfig.HUMIDIFIER_USE.get();
        boolean active;
        if (state.getValue(HumidifierBlock.DRYING)) {
            active = be.tank.getFluidAmount() < be.tank.getCapacity();
            if (active) be.tank.fill(new FluidStack(Fluids.WATER, use), IFluidHandler.FluidAction.EXECUTE);
        } else {
            active = be.tank.getFluidAmount() >= use;
            if (active) be.tank.drain(use, IFluidHandler.FluidAction.EXECUTE);
        }
        if (state.getValue(HumidifierBlock.ACTIVE) != active) level.setBlock(pos, state.setValue(HumidifierBlock.ACTIVE, active), Block.UPDATE_ALL);
    }

    public static void clientTick(Level level, BlockPos pos, BlockState state, HumidifierBlockEntity be) {
        if (!state.getValue(HumidifierBlock.ACTIVE) || level.random.nextFloat() > 0.3f) return;
        if (state.getValue(HumidifierBlock.DRYING)) {
            level.addParticle(ParticleTypes.DRIPPING_WATER, pos.getX() + 0.2 + level.random.nextDouble() * 0.6, pos.getY() + 0.05,
                    pos.getZ() + 0.2 + level.random.nextDouble() * 0.6, 0, 0, 0);
        } else {
            level.addParticle(ParticleTypes.CLOUD, pos.getX() + 0.5 + (level.random.nextDouble() - 0.5) * 0.3, pos.getY() + 1.0,
                    pos.getZ() + 0.5 + (level.random.nextDouble() - 0.5) * 0.3, 0, 0.03, 0);
        }
    }

    public boolean working() {
        return getBlockState().getValue(HumidifierBlock.ACTIVE);
    }

    public boolean drying() {
        return getBlockState().getValue(HumidifierBlock.DRYING);
    }

    public FluidTank tank() {
        return tank;
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        tag.put("Tank", tank.writeToNBT(registries, new CompoundTag()));
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        if (tag.contains("Tank")) tank.readFromNBT(registries, tag.getCompound("Tank"));
    }
}
