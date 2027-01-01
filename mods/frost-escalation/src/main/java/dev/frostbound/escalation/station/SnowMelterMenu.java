package dev.frostbound.escalation.station;

import dev.frostbound.escalation.heating.MachineHeartBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;
import net.neoforged.neoforge.items.SlotItemHandler;

/**
 * The snow melter window, read left to right like the machine works: fuel, snow, the vat, water out into buckets.
 * Slot positions match tools/station_gui.py.
 */
public class SnowMelterMenu extends AbstractContainerMenu {
    public static final int FUEL_X = 36, FUEL_Y = 59, SNOW_X = 36, SNOW_Y = 19, BUCKET_X = 128, BUCKET_IN_Y = 22, BUCKET_OUT_Y = 54;

    private final BlockPos pos;
    private final ContainerData data;

    public SnowMelterMenu(int id, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(id, inventory, buf.readBlockPos(), new ItemStackHandler(SnowMelterBlockEntity.SLOTS),
                new SimpleContainerData(SnowMelterBlockEntity.DATA_COUNT));
    }

    public SnowMelterMenu(int id, Inventory inventory, BlockPos pos, IItemHandler items, ContainerData data) {
        super(Stations.MELTER_MENU.get(), id);
        this.pos = pos;
        this.data = data;
        addSlot(new SlotItemHandler(items, SnowMelterBlockEntity.SLOT_FUEL, FUEL_X, FUEL_Y));
        addSlot(new SlotItemHandler(items, SnowMelterBlockEntity.SLOT_SNOW, SNOW_X, SNOW_Y));
        addSlot(new SlotItemHandler(items, SnowMelterBlockEntity.SLOT_BUCKET_IN, BUCKET_X, BUCKET_IN_Y));
        addSlot(new SlotItemHandler(items, SnowMelterBlockEntity.SLOT_BUCKET_OUT, BUCKET_X, BUCKET_OUT_Y) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                return false;
            }
        });
        for (int row = 0; row < 3; row++) {
            for (int col = 0; col < 9; col++) addSlot(new Slot(inventory, col + row * 9 + 9, 8 + col * 18, 84 + row * 18));
        }
        for (int col = 0; col < 9; col++) addSlot(new Slot(inventory, col, 8 + col * 18, 142));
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
        Slot slot = slots.get(index);
        if (!slot.hasItem()) return ItemStack.EMPTY;
        ItemStack stack = slot.getItem();
        ItemStack copy = stack.copy();
        int machine = SnowMelterBlockEntity.SLOTS, end = slots.size();
        if (index < machine) {
            if (!moveItemStackTo(stack, machine, end, true)) return ItemStack.EMPTY;
        } else {
            boolean moved = false;
            for (int i = 0; i < 3 && !moved; i++) {
                if (slots.get(i).mayPlace(stack)) moved = moveItemStackTo(stack, i, i + 1, false);
            }
            if (!moved) return ItemStack.EMPTY;
        }
        if (stack.isEmpty()) slot.setByPlayer(ItemStack.EMPTY);
        else slot.setChanged();
        return copy;
    }

    @Override
    public boolean stillValid(Player player) {
        BlockState state = player.level().getBlockState(pos);
        return state.is(Stations.MELTER_HEART.get()) && state.getValue(MachineHeartBlock.FORMED)
                && player.distanceToSqr(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5) <= 144;
    }
}
