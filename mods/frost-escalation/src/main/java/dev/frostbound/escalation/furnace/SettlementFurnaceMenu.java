package dev.frostbound.escalation.furnace;

import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeType;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;
import net.neoforged.neoforge.items.SlotItemHandler;

/** The furnace window: three fuel slots, the player's inventory and the numbers of the room. Button 0 upgrades. */
public class SettlementFurnaceMenu extends AbstractContainerMenu {
    public static final int BUTTON_UPGRADE = 0;
    private static final int FUEL_SLOTS = 3;

    private final BlockPos pos;
    private final ContainerData data;

    /** Client side, opened by the server. */
    public SettlementFurnaceMenu(int id, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(id, inventory, buf.readBlockPos(), new ItemStackHandler(FUEL_SLOTS), new SimpleContainerData(SettlementFurnaceBlockEntity.DATA_COUNT));
    }

    public SettlementFurnaceMenu(int id, Inventory inventory, BlockPos pos, IItemHandler fuel, ContainerData data) {
        super(Furnaces.MENU.get(), id);
        this.pos = pos;
        this.data = data;
        for (int i = 0; i < FUEL_SLOTS; i++) addSlot(new SlotItemHandler(fuel, i, 9, 38 + i * 18));
        for (int row = 0; row < 3; row++) {
            for (int col = 0; col < 9; col++) addSlot(new Slot(inventory, col + row * 9 + 9, 8 + col * 18, 124 + row * 18));
        }
        for (int col = 0; col < 9; col++) addSlot(new Slot(inventory, col, 8 + col * 18, 182));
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
        if (id == BUTTON_UPGRADE && player instanceof ServerPlayer sp
                && player.level().getBlockEntity(pos) instanceof SettlementFurnaceBlockEntity furnace) {
            furnace.upgrade(sp);
            return true;
        }
        return false;
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        Slot slot = slots.get(index);
        if (!slot.hasItem()) return ItemStack.EMPTY;
        ItemStack stack = slot.getItem();
        ItemStack copy = stack.copy();
        int playerStart = FUEL_SLOTS, playerEnd = slots.size();
        if (index < FUEL_SLOTS) {
            if (!moveItemStackTo(stack, playerStart, playerEnd, true)) return ItemStack.EMPTY;
        } else if (stack.getBurnTime(RecipeType.SMELTING) > 0) {
            if (!moveItemStackTo(stack, 0, FUEL_SLOTS, false)) return ItemStack.EMPTY;
        } else {
            return ItemStack.EMPTY;
        }
        if (stack.isEmpty()) slot.setByPlayer(ItemStack.EMPTY);
        else slot.setChanged();
        return copy;
    }

    @Override
    public boolean stillValid(Player player) {
        return player.level().getBlockState(pos).is(Furnaces.HEART.get())
                && player.level().getBlockState(pos).getValue(FurnaceHeartBlock.FORMED)
                && player.distanceToSqr(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5) <= 100;
    }
}
