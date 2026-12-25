package dev.frostbound.escalation.underfrost.block;

import javax.annotation.Nullable;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.FlowingFluid;

/** Liquid nitrogen in the world. A plain bucket cracks on it; only the insulated bucket (or a machine) takes it. */
public class NitrogenBlock extends LiquidBlock {
    /** Raised by InsulatedBucketItem around its pickup call. */
    public static final ThreadLocal<Boolean> INSULATED = ThreadLocal.withInitial(() -> false);

    public NitrogenBlock(FlowingFluid fluid, Properties properties) {
        super(fluid, properties);
    }

    @Override
    public ItemStack pickupBlock(@Nullable Player player, LevelAccessor level, BlockPos pos, BlockState state) {
        if (player != null && !INSULATED.get() && !player.getAbilities().instabuild) {
            if (player instanceof ServerPlayer serverPlayer) {
                level.playSound(null, pos, SoundEvents.GLASS_BREAK, SoundSource.PLAYERS, 0.6f, 1.7f);
                serverPlayer.displayClientMessage(Component.translatable("message.frostescalation.bucket_cracks")
                        .withStyle(ChatFormatting.AQUA), true);
            }
            return ItemStack.EMPTY;
        }
        return super.pickupBlock(player, level, pos, state);
    }
}
