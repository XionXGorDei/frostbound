package dev.frostbound.escalation.greenhouse;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.FarmBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.material.Fluids;
import net.neoforged.neoforge.fluids.capability.IFluidHandler;
import net.neoforged.neoforge.fluids.capability.templates.FluidTank;

/** Every five seconds: wet the farmland below, a millibucket of water for each. */
public class SprinklerBlockEntity extends BlockEntity {
    private final FluidTank tank = new FluidTank(4000, s -> s.getFluid().isSame(Fluids.WATER)) {
        @Override
        protected void onContentsChanged() {
            setChanged();
        }
    };
    private int ticks, watered;

    public SprinklerBlockEntity(BlockPos pos, BlockState state) {
        super(Greenhouses.SPRINKLER_BE.get(), pos, state);
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, SprinklerBlockEntity be) {
        if (++be.ticks % 100 == 0) be.water((ServerLevel) level, state);
    }

    public static void clientTick(Level level, BlockPos pos, BlockState state, SprinklerBlockEntity be) {
        if (!state.getValue(SprinklerBlock.ACTIVE) || level.random.nextFloat() > 0.6f) return;
        for (int i = 0; i < 2; i++) {
            double a = level.random.nextDouble() * Math.PI * 2, s = 0.08 + level.random.nextDouble() * 0.08;
            level.addParticle(ParticleTypes.FALLING_WATER, pos.getX() + 0.5 + Math.cos(a) * 0.3, pos.getY() + 0.4,
                    pos.getZ() + 0.5 + Math.sin(a) * 0.3, Math.cos(a) * s, 0, Math.sin(a) * s);
        }
    }

    private void water(ServerLevel level, BlockState state) {
        tank.setCapacity(GreenhouseConfig.SPRINKLER_TANK.get());
        int r = GreenhouseConfig.SPRINKLER_RADIUS.get(), depth = GreenhouseConfig.SPRINKLER_DEPTH.get();
        watered = 0;
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int dx = -r; dx <= r && !tank.isEmpty(); dx++) {
            for (int dz = -r; dz <= r && !tank.isEmpty(); dz++) {
                for (int dy = 1; dy <= depth; dy++) {
                    p.set(worldPosition.getX() + dx, worldPosition.getY() - dy, worldPosition.getZ() + dz);
                    BlockState s = level.getBlockState(p);
                    if (s.getBlock() instanceof FarmBlock) {
                        if (s.getValue(BlockStateProperties.MOISTURE) < 7) {
                            level.setBlock(p, s.setValue(BlockStateProperties.MOISTURE, 7), Block.UPDATE_CLIENTS);
                        }
                        tank.drain(1, IFluidHandler.FluidAction.EXECUTE);
                        watered++;
                        break;
                    }
                    if (!s.isAir() && !s.is(GreenhouseZones.CROPS)) break;
                }
            }
        }
        boolean active = watered > 0;
        if (state.getValue(SprinklerBlock.ACTIVE) != active) level.setBlock(worldPosition, state.setValue(SprinklerBlock.ACTIVE, active), Block.UPDATE_ALL);
    }

    public FluidTank tank() {
        return tank;
    }

    Component status() {
        return Component.translatable("message.frostescalation.sprinkler.status", tank.getFluidAmount(), watered)
                .withStyle(tank.isEmpty() ? ChatFormatting.RED : ChatFormatting.AQUA);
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
