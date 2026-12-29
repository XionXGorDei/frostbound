package dev.frostbound.escalation.underfrost;

import java.util.HashSet;
import java.util.Iterator;
import java.util.Set;

import dev.frostbound.escalation.underfrost.block.IcicleBlock;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.EntityTypeTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.EntityTravelToDimensionEvent;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;

/** Game rules of the Underfrost that need code: the shut Nether, nitrogen, water freezing, no dragon eggs. */
public final class UnderfrostEvents {
    /** Water that appeared in the Underfrost this tick; frozen at the end of the tick (not inside the update). */
    private static final Set<BlockPos> TO_FREEZE = new HashSet<>();

    private UnderfrostEvents() {}

    // ------------------------------------------------------------------ the Nether is shut
    @SubscribeEvent
    public static void onPortalSpawn(BlockEvent.PortalSpawnEvent event) {
        // Also fires on the client while it predicts the fire; the server config may not be there yet.
        if (UnderfrostConfig.SPEC.isLoaded() && !UnderfrostConfig.CLOSE_NETHER.get()) return;
        event.setCanceled(true);
        if (!(event.getLevel() instanceof ServerLevel level)) return;
        BlockPos pos = event.getPos();
        level.playSound(null, pos, SoundEvents.GLASS_BREAK, SoundSource.BLOCKS, 1.0f, 0.6f);
        level.sendParticles(ParticleTypes.SNOWFLAKE, pos.getX() + 0.5, pos.getY() + 1.0, pos.getZ() + 0.5, 30, 0.6, 1.0, 0.6, 0.02);
        for (ServerPlayer player : level.players()) {
            if (player.blockPosition().distSqr(pos) < 16 * 16) {
                player.displayClientMessage(Component.translatable("message.frostescalation.nether_sealed").withStyle(ChatFormatting.AQUA), true);
            }
        }
    }

    @SubscribeEvent
    public static void onTravel(EntityTravelToDimensionEvent event) {
        if (event.getDimension() != Level.NETHER || !UnderfrostConfig.CLOSE_NETHER.get()) return;
        Entity entity = event.getEntity();
        if (entity instanceof ServerPlayer player && player.hasPermissions(2) && (player.isCreative() || player.isSpectator())) return;
        event.setCanceled(true);
    }

    // ------------------------------------------------------------------ liquid nitrogen
    @SubscribeEvent
    public static void onEntityTick(EntityTickEvent.Post event) {
        Entity entity = event.getEntity();
        if (entity.level().isClientSide || !(entity instanceof LivingEntity living)) return;
        if (living instanceof ServerPlayer player && player.tickCount % 10 == 0 && Underfrost.is(player.level())) hazards(player);
        if (!living.isInFluidType(UnderfrostFluids.NITROGEN_TYPE.get())) return;
        living.clearFire();
        if (living instanceof Player player && (player.isCreative() || player.isSpectator())) return;
        if (living.canFreeze()) {
            living.setTicksFrozen(Math.min(living.getTicksFrozen() + 8, living.getTicksRequiredToFreeze() + 80));
        }
        if (living.tickCount % 10 == 0 && !living.getType().is(EntityTypeTags.FREEZE_IMMUNE_ENTITY_TYPES)) {
            float damage = (float) (UnderfrostConfig.NITROGEN_DAMAGE.get() / 2.0);
            if (damage > 0f) living.hurt(living.damageSources().freeze(), damage);
        }
    }

    // ------------------------------------------------------------------ icicles and the soul valley
    private static void hazards(ServerPlayer player) {
        if (player.isCreative() || player.isSpectator()) return;
        ServerLevel level = player.serverLevel();
        // An icicle up to 10 blocks over the head may crack loose; the crack gives a moment to step aside.
        BlockPos.MutableBlockPos p = player.blockPosition().mutable().move(0, 2, 0);
        for (int i = 0; i < 10; i++, p.move(0, 1, 0)) {
            BlockState state = level.getBlockState(p);
            if (state.isAir()) continue;
            if (state.getBlock() instanceof IcicleBlock && level.random.nextFloat() < 0.3f) IcicleBlock.crack(level, p, 14);
            break;
        }
        // Frozen souls drag at the feet in their valley; Soul Speed boots walk over them.
        if (player.tickCount % 20 == 0) {
            BlockPos below = player.getBlockPosBelowThatAffectsMyMovement();
            if (level.getBlockState(below).is(BlockTags.SOUL_SPEED_BLOCKS) && level.getBiome(below).is(Underfrost.SOUL_VALLEY)) {
                var soulSpeed = level.registryAccess().registryOrThrow(Registries.ENCHANTMENT).getHolderOrThrow(Enchantments.SOUL_SPEED);
                if (EnchantmentHelper.getEnchantmentLevel(soulSpeed, player) == 0) {
                    player.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 50, 0, true, false, true));
                    level.sendParticles(ParticleTypes.SOUL, player.getX(), player.getY() + 0.1, player.getZ(), 2, 0.3, 0.05, 0.3, 0.01);
                }
            }
        }
    }

    // ------------------------------------------------------------------ water freezes at once
    @SubscribeEvent
    public static void onNeighborNotify(BlockEvent.NeighborNotifyEvent event) {
        if (!(event.getLevel() instanceof ServerLevel level) || !Underfrost.is(level)) return;
        if (event.getState().getFluidState().is(FluidTags.WATER) && UnderfrostConfig.WATER_FREEZES.get()) {
            TO_FREEZE.add(event.getPos().immutable());
        }
    }

    @SubscribeEvent
    public static void onLevelTick(LevelTickEvent.Post event) {
        if (TO_FREEZE.isEmpty() || !(event.getLevel() instanceof ServerLevel level) || !Underfrost.is(level)) return;
        int budget = 2048;
        Iterator<BlockPos> it = TO_FREEZE.iterator();
        while (it.hasNext() && budget-- > 0) {
            BlockPos pos = it.next();
            it.remove();
            if (!level.isLoaded(pos)) continue;
            BlockState state = level.getBlockState(pos);
            if (!state.getFluidState().is(FluidTags.WATER)) continue;
            if (state.is(Blocks.WATER)) {
                level.setBlockAndUpdate(pos, state.getFluidState().isSource() ? Blocks.ICE.defaultBlockState() : Blocks.AIR.defaultBlockState());
            } else if (state.hasProperty(BlockStateProperties.WATERLOGGED)) {
                level.setBlockAndUpdate(pos, state.setValue(BlockStateProperties.WATERLOGGED, false));
            } else {
                continue;
            }
            if (level.random.nextInt(4) == 0) {
                level.playSound(null, pos, SoundEvents.GLASS_HIT, SoundSource.BLOCKS, 0.5f, 1.6f);
            }
        }
    }

    // ------------------------------------------------------------------ dragons cannot be tamed: no eggs anywhere
    @SubscribeEvent
    public static void onDrops(LivingDropsEvent event) {
        event.getDrops().removeIf(drop -> isDragonEgg(drop.getItem()));
    }

    @SubscribeEvent
    public static void onJoin(EntityJoinLevelEvent event) {
        if (event.getEntity() instanceof ItemEntity item && isDragonEgg(item.getItem())) event.setCanceled(true);
    }

    private static boolean isDragonEgg(ItemStack stack) {
        if (stack.isEmpty()) return false;
        ResourceLocation id = BuiltInRegistries.ITEM.getKey(stack.getItem());
        return "iceandfire".equals(id.getNamespace()) && id.getPath().startsWith("dragonegg");
    }
}
