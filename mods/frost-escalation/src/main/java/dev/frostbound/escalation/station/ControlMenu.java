package dev.frostbound.escalation.station;

import dev.frostbound.escalation.heating.MachineHeartBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;

/** The base control panel window: no slots; button 100 + i shows where machine i stands. */
public class ControlMenu extends AbstractContainerMenu {
    public static final int BUTTON_SHOW = 100;
    private final BlockPos pos;
    private final ContainerData data;

    public ControlMenu(int id, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(id, inventory, buf.readBlockPos(), new SimpleContainerData(ControlPanelBlockEntity.DATA_COUNT));
    }

    public ControlMenu(int id, Inventory inventory, BlockPos pos, ContainerData data) {
        super(Stations.PANEL_MENU.get(), id);
        this.pos = pos;
        this.data = data;
        addDataSlots(data);
    }

    public int get(int index) {
        return data.get(index);
    }

    @Override
    public boolean clickMenuButton(Player player, int id) {
        if (id >= BUTTON_SHOW && id < BUTTON_SHOW + ControlPanelBlockEntity.MAX && player instanceof ServerPlayer sp
                && player.level().getBlockEntity(pos) instanceof ControlPanelBlockEntity panel) {
            panel.highlight(sp, id - BUTTON_SHOW);
            return true;
        }
        return false;
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        return ItemStack.EMPTY;
    }

    @Override
    public boolean stillValid(Player player) {
        BlockState state = player.level().getBlockState(pos);
        return state.is(Stations.PANEL_HEART.get()) && state.getValue(MachineHeartBlock.FORMED)
                && player.distanceToSqr(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5) <= 144;
    }
}
