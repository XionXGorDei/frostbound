package dev.frostbound.escalation.greenhouse;

import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.item.ItemStack;

/** The climate controller window: no slots, only the numbers of the greenhouse. Button 0 upgrades. */
public class ClimateMenu extends AbstractContainerMenu {
    public static final int BUTTON_UPGRADE = 0;
    private final BlockPos pos;
    private final ContainerData data;

    public ClimateMenu(int id, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(id, inventory, buf.readBlockPos(), new SimpleContainerData(ClimateControllerBlockEntity.DATA_COUNT));
    }

    public ClimateMenu(int id, Inventory inventory, BlockPos pos, ContainerData data) {
        super(Greenhouses.MENU.get(), id);
        this.pos = pos;
        this.data = data;
        addDataSlots(data);
    }

    public int get(int i) {
        return data.get(i);
    }

    @Override
    public boolean clickMenuButton(Player player, int id) {
        if (id == BUTTON_UPGRADE && player instanceof ServerPlayer sp && player.level().getBlockEntity(pos) instanceof ClimateControllerBlockEntity be) {
            be.upgrade(sp);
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
        return player.level().getBlockState(pos).is(Greenhouses.CONTROLLER.get())
                && player.distanceToSqr(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5) <= 100;
    }
}
