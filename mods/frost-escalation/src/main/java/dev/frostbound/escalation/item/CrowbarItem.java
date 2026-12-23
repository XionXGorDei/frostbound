package dev.frostbound.escalation.item;

import java.util.List;

import dev.frostbound.escalation.ModTags;
import dev.frostbound.escalation.block.RuinSafeBlock;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EquipmentSlotGroup;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.UseAnim;
import net.minecraft.world.item.component.ItemAttributeModifiers;
import net.minecraft.world.item.component.Tool;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Takes salvage apart fast (1.5 s instead of 4) for the full yield, pries ruin safes open in 5 s of holding
 * right-click. Prying is loud: monsters within 24 blocks come for whoever is doing it.
 */
public class CrowbarItem extends Item {
    public static final int PRY_TICKS = 100;
    private static final double NOISE_RADIUS = 24;

    public CrowbarItem(Properties properties) {
        super(properties);
    }

    public static Properties properties() {
        return new Item.Properties().durability(320)
                .component(DataComponents.TOOL, new Tool(List.of(Tool.Rule.minesAndDrops(ModTags.SALVAGE, 8f / 3f)), 1f, 1))
                .attributes(ItemAttributeModifiers.builder()
                        .add(Attributes.ATTACK_DAMAGE, new AttributeModifier(BASE_ATTACK_DAMAGE_ID, 4.0, AttributeModifier.Operation.ADD_VALUE), EquipmentSlotGroup.MAINHAND)
                        .add(Attributes.ATTACK_SPEED, new AttributeModifier(BASE_ATTACK_SPEED_ID, -2.8, AttributeModifier.Operation.ADD_VALUE), EquipmentSlotGroup.MAINHAND)
                        .build());
    }

    @Override
    public InteractionResult useOn(UseOnContext context) {
        Player player = context.getPlayer();
        if (player != null && isLockedSafe(context.getLevel().getBlockState(context.getClickedPos()))) {
            player.startUsingItem(context.getHand());
            return InteractionResult.CONSUME;
        }
        return InteractionResult.PASS;
    }

    @Override
    public int getUseDuration(ItemStack stack, LivingEntity entity) {
        return PRY_TICKS;
    }

    @Override
    public UseAnim getUseAnimation(ItemStack stack) {
        return UseAnim.BRUSH;
    }

    @Override
    public void onUseTick(Level level, LivingEntity entity, ItemStack stack, int remainingUseDuration) {
        BlockHitResult hit = entity instanceof Player player ? target(player) : null;
        if (hit == null) {
            entity.releaseUsingItem();
            return;
        }
        int used = PRY_TICKS - remainingUseDuration;
        Vec3 at = hit.getLocation();
        if (level.isClientSide) {
            if (used % 4 == 0) {
                for (int i = 0; i < 3; i++) {
                    level.addParticle(ParticleTypes.CRIT, at.x, at.y, at.z,
                            (level.random.nextDouble() - 0.5) * 0.3, level.random.nextDouble() * 0.2, (level.random.nextDouble() - 0.5) * 0.3);
                }
            }
            return;
        }
        if (used % 20 == 5 && entity instanceof ServerPlayer player) {
            BlockPos pos = hit.getBlockPos();
            level.playSound(null, pos, SoundEvents.ANVIL_HIT, SoundSource.BLOCKS, 0.9f, 0.7f + level.random.nextFloat() * 0.3f);
            level.playSound(null, pos, SoundEvents.CHAIN_HIT, SoundSource.BLOCKS, 1f, 0.6f);
            alertMonsters((ServerLevel) level, player, pos);
            int filled = Math.round(10f * used / PRY_TICKS);
            player.displayClientMessage(Component.translatable("item.frostescalation.crowbar.prying",
                    Component.literal("■".repeat(filled)).withStyle(ChatFormatting.GOLD)
                            .append(Component.literal("■".repeat(10 - filled)).withStyle(ChatFormatting.DARK_GRAY))), true);
        }
    }

    @Override
    public ItemStack finishUsingItem(ItemStack stack, Level level, LivingEntity entity) {
        if (!level.isClientSide && entity instanceof ServerPlayer player) {
            BlockHitResult hit = target(player);
            if (hit != null) {
                RuinSafeBlock.pryOpen(level, hit.getBlockPos(), level.getBlockState(hit.getBlockPos()), player);
                stack.hurtAndBreak(4, player, LivingEntity.getSlotForHand(player.getUsedItemHand()));
            }
        }
        return stack;
    }

    @Override
    public boolean hurtEnemy(ItemStack stack, LivingEntity target, LivingEntity attacker) {
        stack.hurtAndBreak(1, attacker, net.minecraft.world.entity.EquipmentSlot.MAINHAND);
        return true;
    }

    @Override
    public boolean isValidRepairItem(ItemStack stack, ItemStack repairCandidate) {
        return repairCandidate.is(Items.IRON_INGOT);
    }

    /** The locked safe the player is looking at, or null. */
    private static BlockHitResult target(Player player) {
        HitResult hit = ProjectileUtil.getHitResultOnViewVector(player, e -> false, player.blockInteractionRange());
        if (hit instanceof BlockHitResult block && hit.getType() == HitResult.Type.BLOCK
                && isLockedSafe(player.level().getBlockState(block.getBlockPos()))) return block;
        return null;
    }

    private static boolean isLockedSafe(BlockState state) {
        return state.getBlock() instanceof RuinSafeBlock && !state.getValue(RuinSafeBlock.OPEN);
    }

    private static void alertMonsters(ServerLevel level, ServerPlayer player, BlockPos pos) {
        if (player.isCreative() || player.isSpectator()) return;
        for (Monster monster : level.getEntitiesOfClass(Monster.class, new AABB(pos).inflate(NOISE_RADIUS))) {
            if (monster.getTarget() == null && monster.canAttack(player)) monster.setTarget(player);
        }
    }
}
