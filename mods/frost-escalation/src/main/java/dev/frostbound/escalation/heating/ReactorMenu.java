package dev.frostbound.escalation.heating;

import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.item.ItemStack;

/** The reactor window: no slots (energy and nitrogen come by cable and pipe), only the numbers. Button 0 upgrades. */
public class ReactorMenu extends AbstractContainerMenu {
    public static final int BUTTON_UPGRADE = 0;

    private final BlockPos pos;
    private final ContainerData data;

    public ReactorMenu(int id, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(id, inventory, buf.readBlockPos(), new SimpleContainerData(HeatSourceBlockEntity.DATA_COUNT));
    }

    public ReactorMenu(int id, Inventory inventory, BlockPos pos, ContainerData data) {
        super(Heating.REACTOR_MENU.get(), id);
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
    public boolean clickMenuButton(Player player, int id) {
        if (id == BUTTON_UPGRADE && player instanceof ServerPlayer sp && player.level().getBlockEntity(pos) instanceof HeatSourceBlockEntity source) {
            source.upgrade(sp);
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
        return HeatingMenus.valid(player, pos, Heating.REACTOR_CONTROLLER.get());
    }
}
