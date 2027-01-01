package dev.frostbound.escalation.station;

import dev.frostbound.escalation.heating.MachineHeartBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;

/** The weather station window: no slots, only the forecast in container data. */
public class WeatherMenu extends AbstractContainerMenu {
    private final BlockPos pos;
    private final ContainerData data;

    public WeatherMenu(int id, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(id, inventory, buf.readBlockPos(), new SimpleContainerData(WeatherStationBlockEntity.DATA_COUNT));
    }

    public WeatherMenu(int id, Inventory inventory, BlockPos pos, ContainerData data) {
        super(Stations.WEATHER_MENU.get(), id);
        this.pos = pos;
        this.data = data;
        addDataSlots(data);
    }

    public int get(int index) {
        return data.get(index);
    }

    public BlockPos pos() {
        return pos;
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        return ItemStack.EMPTY;
    }

    @Override
    public boolean stillValid(Player player) {
        BlockState state = player.level().getBlockState(pos);
        return state.is(Stations.WEATHER_HEART.get()) && state.getValue(MachineHeartBlock.FORMED)
                && player.distanceToSqr(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5) <= 144;
    }
}
