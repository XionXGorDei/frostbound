package dev.frostbound.escalation.underfrost.block;

import dev.frostbound.escalation.underfrost.UnderfrostBlocks;
import dev.frostbound.escalation.underfrost.UnderfrostConfig;
import dev.frostbound.escalation.underfrost.block.CryoGeyserBlock.Phase;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/** Drives the geyser cycle: idle (6–14 s) → rumbling (1.5 s) → erupting (2.5 s), and does the throwing and freezing. */
public class CryoGeyserBlockEntity extends BlockEntity {
    private static final int RUMBLE_TICKS = 30;
    private static final int ERUPT_TICKS = 50;

    private int timer = -1;

    public CryoGeyserBlockEntity(BlockPos pos, BlockState state) {
        super(UnderfrostBlocks.GEYSER_ENTITY.get(), pos, state);
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, CryoGeyserBlockEntity geyser) {
        Phase phase = state.getValue(CryoGeyserBlock.PHASE);
        if (geyser.timer < 0) geyser.timer = idleTicks(level.random);
        if (--geyser.timer <= 0) {
            Phase next = switch (phase) {
                case IDLE -> Phase.RUMBLING;
                case RUMBLING -> Phase.ERUPTING;
                case ERUPTING -> Phase.IDLE;
            };
            geyser.timer = switch (next) {
                case RUMBLING -> RUMBLE_TICKS;
                case ERUPTING -> ERUPT_TICKS;
                case IDLE -> idleTicks(level.random);
            };
            level.setBlock(pos, state.setValue(CryoGeyserBlock.PHASE, next), 3);
            if (next == Phase.RUMBLING) {
                level.playSound(null, pos, SoundEvents.BASALT_BREAK, SoundSource.BLOCKS, 1.0f, 0.5f);
                level.playSound(null, pos, SoundEvents.BUBBLE_COLUMN_WHIRLPOOL_AMBIENT, SoundSource.BLOCKS, 1.0f, 0.6f);
            } else if (next == Phase.ERUPTING) {
                level.playSound(null, pos, SoundEvents.FIRE_EXTINGUISH, SoundSource.BLOCKS, 2.0f, 0.5f);
                level.playSound(null, pos, SoundEvents.BUBBLE_COLUMN_UPWARDS_INSIDE, SoundSource.BLOCKS, 2.0f, 0.7f);
            }
            return;
        }
        if (phase != Phase.ERUPTING) return;
        if (geyser.timer % 12 == 0) level.playSound(null, pos, SoundEvents.LAVA_EXTINGUISH, SoundSource.BLOCKS, 1.2f, 0.6f);
        int height = column(level, pos);
        double launch = UnderfrostConfig.GEYSER_LAUNCH.get();
        AABB box = new AABB(pos.getX() - 0.2, pos.getY() + 1, pos.getZ() - 0.2, pos.getX() + 1.2, pos.getY() + 1 + height, pos.getZ() + 1.2);
        for (Entity entity : level.getEntities((Entity) null, box, e -> !e.isSpectator() && !(e instanceof net.minecraft.world.entity.player.Player p && p.getAbilities().flying))) {
            Vec3 motion = entity.getDeltaMovement();
            entity.setDeltaMovement(motion.x * 0.6, Math.max(motion.y, launch), motion.z * 0.6);
            entity.hurtMarked = true;
            entity.resetFallDistance();
            if (entity instanceof LivingEntity living && living.canFreeze()) {
                living.setTicksFrozen(Math.min(living.getTicksFrozen() + 10, living.getTicksRequiredToFreeze() + 160));
            }
        }
    }

    public static void clientTick(Level level, BlockPos pos, BlockState state, CryoGeyserBlockEntity geyser) {
        Phase phase = state.getValue(CryoGeyserBlock.PHASE);
        RandomSource random = level.random;
        double cx = pos.getX() + 0.5;
        double cz = pos.getZ() + 0.5;
        if (phase == Phase.RUMBLING) {
            for (int i = 0; i < 2; i++) {
                level.addParticle(ParticleTypes.SNOWFLAKE, cx + (random.nextDouble() - 0.5) * 0.8, pos.getY() + 1.05,
                        cz + (random.nextDouble() - 0.5) * 0.8, 0, 0.08 + random.nextDouble() * 0.08, 0);
            }
        } else if (phase == Phase.ERUPTING) {
            int height = column(level, pos);
            for (int i = 0; i < 6; i++) {
                double speed = 0.6 + random.nextDouble() * 0.5;
                level.addAlwaysVisibleParticle(ParticleTypes.CLOUD, true, cx + (random.nextDouble() - 0.5) * 0.5, pos.getY() + 1.0,
                        cz + (random.nextDouble() - 0.5) * 0.5, (random.nextDouble() - 0.5) * 0.08, speed * height / 14.0, (random.nextDouble() - 0.5) * 0.08);
            }
            for (int i = 0; i < 3; i++) {
                level.addAlwaysVisibleParticle(ParticleTypes.SNOWFLAKE, true, cx + (random.nextDouble() - 0.5) * 0.9,
                        pos.getY() + 1.0 + random.nextDouble() * height, cz + (random.nextDouble() - 0.5) * 0.9,
                        (random.nextDouble() - 0.5) * 0.3, 0.2 + random.nextDouble() * 0.4, (random.nextDouble() - 0.5) * 0.3);
            }
        }
    }

    /** Free height above the vent, capped by the config: the column stops at the first solid block. */
    private static int column(Level level, BlockPos pos) {
        // Server configs reach clients on login; before that (or without a server) use the default.
        int max = UnderfrostConfig.SPEC.isLoaded() ? UnderfrostConfig.GEYSER_HEIGHT.get() : 10;
        BlockPos.MutableBlockPos cursor = pos.mutable();
        for (int i = 1; i <= max; i++) {
            cursor.setY(pos.getY() + i);
            if (level.getBlockState(cursor).isSolid()) return i - 1;
        }
        return max;
    }

    private static int idleTicks(RandomSource random) {
        int lo = UnderfrostConfig.GEYSER_MIN_IDLE.get() * 20;
        int hi = Math.max(lo, UnderfrostConfig.GEYSER_MAX_IDLE.get() * 20);
        return lo + random.nextInt(hi - lo + 1);
    }
}
