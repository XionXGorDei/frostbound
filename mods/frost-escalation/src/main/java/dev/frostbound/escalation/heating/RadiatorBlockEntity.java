package dev.frostbound.escalation.heating;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

import javax.annotation.Nullable;

import dev.frostbound.escalation.furnace.FurnaceConfig;
import dev.frostbound.escalation.furnace.FurnaceRooms;
import dev.frostbound.escalation.furnace.FurnaceWeather;
import dev.frostbound.escalation.furnace.HeatRoom;
import dev.frostbound.escalation.furnace.OutsideTemperature;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * A radiator's room. The first radiator to find a room owns it and runs its air (RoomHeat); other radiators in the same
 * room follow it: they pass on the heat they get, and the owner asks for the room's need split between all of them.
 * Heat sources take {@link #wanted()} each second and {@link #receive} what they send (first come, first served).
 */
public class RadiatorBlockEntity extends BlockEntity {
    private static final Map<ResourceKey<Level>, Map<BlockPos, RadiatorBlockEntity>> OWNERS = new HashMap<>();

    private final RoomHeat heat = new RoomHeat();
    @Nullable
    private BlockPos owner;
    private int followers, pendingFollowers;
    private double share, wanted, received, ownIn, lastOwnIn;
    private int scanTimer, ticks;
    private double outC;

    public RadiatorBlockEntity(BlockPos pos, BlockState state) {
        super(Heating.RADIATOR_BE.get(), pos, state);
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, RadiatorBlockEntity be) {
        be.tick((ServerLevel) level);
    }

    private void tick(ServerLevel level) {
        ticks++;
        if (--scanTimer <= 0) {
            scanTimer = FurnaceConfig.SCAN_INTERVAL.get();
            rescan(level);
        }
        if (ticks % 20 == 0) step(level);
    }

    private void rescan(ServerLevel level) {
        Map<BlockPos, RadiatorBlockEntity> owners = OWNERS.computeIfAbsent(level.dimension(), k -> new HashMap<>());
        BlockPos front = worldPosition.relative(getBlockState().getValue(RadiatorBlock.FACING));
        owner = null;
        for (Map.Entry<BlockPos, RadiatorBlockEntity> e : owners.entrySet()) {
            RadiatorBlockEntity o = e.getValue();
            if (o == this || o.isRemoved() || o.owner != null) continue;
            if (o.heat.room().contains(front)) {
                owner = e.getKey();
                break;
            }
        }
        if (owner == null) {
            heat.setRoom(HeatRoom.scan(level, List.of(worldPosition), worldPosition.getY() + 1, worldPosition,
                    HeatingConfig.RADIATOR_VOLUME.get(), HeatingConfig.RADIATOR_REACH.get()));
            owners.put(worldPosition.immutable(), this);
        } else {
            owners.remove(worldPosition);
            heat.setRoom(HeatRoom.NONE);
            FurnaceRooms.remove(level, worldPosition);
        }
    }

    private void step(ServerLevel level) {
        outC = OutsideTemperature.at(level, new BlockPos(worldPosition.getX(),
                level.getHeight(Heightmap.Types.MOTION_BLOCKING, worldPosition.getX(), worldPosition.getZ()) + 1, worldPosition.getZ()));
        double[] factors = FurnaceWeather.openingFactors(level);
        double most = HeatingConfig.RADIATOR_POWER.get();
        lastOwnIn = ownIn;
        ownIn = 0;
        RadiatorBlockEntity o = ownerEntity();
        if (o == null) {
            owner = null;
            followers = pendingFollowers;
            pendingFollowers = 0;
            heat.step(received, outC, factors);
            heat.publish(level, worldPosition);
            received = 0;
            int n = 1 + followers;
            share = heat.demand(outC, factors, n * most) / n;
        } else {
            o.pendingFollowers++;
            share = o.share;
        }
        wanted = share;
        setChanged();
    }

    @Nullable
    private RadiatorBlockEntity ownerEntity() {
        if (owner == null || level == null) return null;
        if (level.isLoaded(owner) && level.getBlockEntity(owner) instanceof RadiatorBlockEntity o && o.owner == null && !o.isRemoved()) return o;
        scanTimer = 0;
        return null;
    }

    /** Heat this radiator still takes this second. */
    public double wanted() {
        return wanted;
    }

    public void receive(double q) {
        if (q <= 0) return;
        wanted = Math.max(0, wanted - q);
        ownIn += q;
        RadiatorBlockEntity o = ownerEntity();
        if (o != null) o.received += q;
        else received += q;
    }

    /** The air of the room it heats (its own or its owner's), NaN without a room. */
    public double roomCelsius() {
        RadiatorBlockEntity o = ownerEntity();
        RoomHeat h = o != null ? o.heat : heat;
        return h.room().exists() ? h.celsius() : Double.NaN;
    }

    public int trend() {
        RadiatorBlockEntity o = ownerEntity();
        return (o != null ? o.heat : heat).trend();
    }

    /** Share of its most heat it gave last second, 0..1. */
    public double load() {
        return lastOwnIn / HeatingConfig.RADIATOR_POWER.get();
    }

    Component status() {
        double c = roomCelsius();
        MutableComponent line = Double.isNaN(c)
                ? Component.translatable("message.frostescalation.radiator.no_room").withStyle(ChatFormatting.RED)
                : Component.translatable("message.frostescalation.radiator.room").withStyle(ChatFormatting.GRAY).append(" ").append(RadiatorBlock.degrees(c));
        line.append(Component.literal("  ·  ").withStyle(ChatFormatting.DARK_GRAY));
        if (lastOwnIn <= 0) {
            line.append(Component.translatable("message.frostescalation.radiator.cold").withStyle(ChatFormatting.AQUA));
        } else {
            line.append(Component.translatable("message.frostescalation.radiator.load", Math.round(load() * 100)).withStyle(ChatFormatting.GOLD));
        }
        return line;
    }

    void forget() {
        if (level == null) return;
        Map<BlockPos, RadiatorBlockEntity> owners = OWNERS.get(level.dimension());
        if (owners != null && owners.get(worldPosition) == this) owners.remove(worldPosition);
        FurnaceRooms.remove(level, worldPosition);
    }

    @Override
    public void setRemoved() {
        super.setRemoved();
        forget();
    }

    @Override
    public void onChunkUnloaded() {
        super.onChunkUnloaded();
        forget();
    }

    public static void onLevelUnload(net.neoforged.neoforge.event.level.LevelEvent.Unload event) {
        if (event.getLevel() instanceof Level level) OWNERS.remove(level.dimension());
    }

    @Override
    protected void saveAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.saveAdditional(tag, registries);
        if (!Double.isNaN(heat.celsius())) tag.putDouble("Room", heat.celsius());
    }

    @Override
    protected void loadAdditional(CompoundTag tag, HolderLookup.Provider registries) {
        super.loadAdditional(tag, registries);
        heat.setCelsius(tag.contains("Room") ? tag.getDouble("Room") : Double.NaN);
    }
}
