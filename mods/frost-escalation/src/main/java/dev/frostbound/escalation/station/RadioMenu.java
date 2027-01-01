package dev.frostbound.escalation.station;

import dev.frostbound.escalation.heating.MachineHeartBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;

/** The radio station window: no slots; buttons scan, draw a map, call the caravan, choose a ruin (10 + index). */
public class RadioMenu extends AbstractContainerMenu {
    private final BlockPos pos;
    private final ContainerData data;

    public RadioMenu(int id, Inventory inventory, RegistryFriendlyByteBuf buf) {
        this(id, inventory, buf.readBlockPos(), new SimpleContainerData(RadioBlockEntity.DATA_COUNT));
    }

    public RadioMenu(int id, Inventory inventory, BlockPos pos, ContainerData data) {
        super(Stations.RADIO_MENU.get(), id);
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
        if (!(player instanceof ServerPlayer sp) || !(player.level().getBlockEntity(pos) instanceof RadioBlockEntity radio)) return false;
        switch (id) {
            case RadioBlockEntity.BUTTON_SCAN -> radio.scan((ServerLevel) player.level());
            case RadioBlockEntity.BUTTON_MAP -> radio.map(sp);
            case RadioBlockEntity.BUTTON_CARAVAN -> radio.caravan(sp);
            default -> {
                if (id >= RadioBlockEntity.BUTTON_SELECT && id < RadioBlockEntity.BUTTON_SELECT + RadioBlockEntity.MAX_RUINS) {
                    radio.select(id - RadioBlockEntity.BUTTON_SELECT);
                } else {
                    return false;
                }
            }
        }
        return true;
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        return ItemStack.EMPTY;
    }

    @Override
    public boolean stillValid(Player player) {
        BlockState state = player.level().getBlockState(pos);
        return state.is(Stations.RADIO_HEART.get()) && state.getValue(MachineHeartBlock.FORMED)
                && player.distanceToSqr(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5) <= 144;
    }
}
