package dev.frostbound.escalation.client.furnace;

import java.util.List;

import dev.frostbound.escalation.furnace.FurnaceHeartBlock;
import dev.frostbound.escalation.furnace.FurnacePattern;
import dev.frostbound.escalation.furnace.Furnaces;
import dev.frostbound.escalation.furnace.HeatRoom;
import dev.frostbound.escalation.furnace.Insulation;
import dev.frostbound.escalation.furnace.SettlementFurnaceBlockEntity;
import dev.frostbound.escalation.particle.ModParticles;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;

/**
 * What a furnace shows around it: smoke from the flue, the crackle of the fire, and the leaks of its room. Where warm
 * air escapes it turns to vapour in the cold (the upper part of an opening); where cold air comes in, snowflakes slide
 * inwards along the floor (the lower part). Closed doors and glass only breathe a little frost.
 */
public final class FurnaceFx {
    private FurnaceFx() {}

    public static void tick(Level level, BlockPos heart, BlockState state, SettlementFurnaceBlockEntity be) {
        Player player = Minecraft.getInstance().player;
        if (player == null || player.distanceToSqr(heart.getCenter()) > 48 * 48) return;
        RandomSource r = level.random;
        Direction facing = state.getValue(FurnaceHeartBlock.FACING);
        boolean lit = state.getValue(FurnaceHeartBlock.LIT);
        if (lit) {
            if (r.nextInt(3) == 0) smoke(level, heart, facing, r);
            if (r.nextInt(60) == 0) {
                level.playLocalSound(heart.getX() + 0.5, heart.getY() + 0.5, heart.getZ() + 0.5, SoundEvents.FURNACE_FIRE_CRACKLE,
                        SoundSource.BLOCKS, 0.9f, 0.8f + r.nextFloat() * 0.2f, false);
            }
        }
        double diff = be.roomCelsius() - be.outsideCelsius();
        List<HeatRoom.Leak> leaks = be.clientLeaks();
        if (leaks.isEmpty() || Double.isNaN(diff) || diff < 4 || level.getGameTime() % 2 != 0) return;
        // the warmer the room against the outside, the more it steams
        double strength = Math.min(1.0, diff / 25.0);
        for (HeatRoom.Leak leak : leaks) {
            double chance = switch (leak.kind()) {
                case OPEN -> 0.7;
                case LEAKY -> 0.35;
                default -> 0.04;
            } * strength;
            if (r.nextDouble() < chance) leak(level, be, leak, r);
        }
    }

    private static boolean sameOpening(List<HeatRoom.Leak> leaks, BlockPos cell, Direction d) {
        long key = cell.asLong();
        for (HeatRoom.Leak l : leaks) {
            if (l.cell() == key && l.dir() == d && (l.kind() == Insulation.Kind.OPEN || l.kind() == Insulation.Kind.LEAKY)) return true;
        }
        return false;
    }

    private static void smoke(Level level, BlockPos heart, Direction facing, RandomSource r) {
        BlockPos top = FurnacePattern.flueTop(heart, facing).above();
        while (level.getBlockState(top).is(Furnaces.FLUE.get())) top = top.above();
        level.addAlwaysVisibleParticle(ParticleTypes.CAMPFIRE_COSY_SMOKE, true,
                top.getX() + 0.5 + (r.nextDouble() - 0.5) * 0.2, top.getY() + 0.1, top.getZ() + 0.5 + (r.nextDouble() - 0.5) * 0.2,
                0, 0.05 + r.nextDouble() * 0.02, 0);
    }

    private static void leak(Level level, SettlementFurnaceBlockEntity be, HeatRoom.Leak leak, RandomSource r) {
        BlockPos cell = BlockPos.of(leak.cell());
        Direction d = leak.dir();
        // a point on the face, a little outside the room
        double x = cell.getX() + 0.5 + d.getStepX() * 0.5, y = cell.getY() + 0.5 + d.getStepY() * 0.5, z = cell.getZ() + 0.5 + d.getStepZ() * 0.5;
        double u = (r.nextDouble() - 0.5) * 0.8, v = (r.nextDouble() - 0.5) * 0.8;
        switch (d.getAxis()) {
            case X -> { y += u; z += v; }
            case Y -> { x += u; z += v; }
            default -> { x += u; y += v; }
        }
        boolean opening = leak.kind() == Insulation.Kind.OPEN || leak.kind() == Insulation.Kind.LEAKY;
        if (!opening) {
            // a closed door, a pane, glass: a faint cold draft runs down the inside
            if (r.nextInt(6) != 0) return;
            level.addParticle(ParticleTypes.SNOWFLAKE, x - d.getStepX() * 0.15, y, z - d.getStepZ() * 0.15, 0, -0.02, 0);
            return;
        }
        // in an opening warm air leaves through its upper part and cold air comes in through its lower part
        boolean high = switch (d) {
            case UP -> true;
            case DOWN -> false;
            default -> {
                boolean above = sameOpening(be.clientLeaks(), cell.above(), d), below = sameOpening(be.clientLeaks(), cell.below(), d);
                if (above != below) yield below;
                // one block high (or the middle of a tall one): the upper half of the face blows out
                yield above ? r.nextBoolean() : y > cell.getY() + 0.5;
            }
        };
        if (high) {
            // warm air leaves and turns to vapour in the cold
            level.addParticle(ParticleTypes.CLOUD, x, y, z, d.getStepX() * 0.05, 0.015 + d.getStepY() * 0.05, d.getStepZ() * 0.05);
            if (r.nextInt(2) == 0) {
                level.addParticle(ModParticles.BREATH.get(), x, y, z, d.getStepX() * 0.12, 0.03, d.getStepZ() * 0.12);
            }
        } else {
            // cold air slides in along the floor
            level.addParticle(ParticleTypes.SNOWFLAKE, x + d.getStepX() * 0.3, y, z + d.getStepZ() * 0.3,
                    -d.getStepX() * 0.11, -0.01, -d.getStepZ() * 0.11);
        }
    }
}
