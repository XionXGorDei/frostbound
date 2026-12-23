package dev.frostbound.escalation.client;

import org.jetbrains.annotations.Nullable;

import com.mojang.blaze3d.systems.RenderSystem;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.Mth;
import net.minecraft.world.level.block.AbstractFurnaceBlock;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;

/**
 * Frost on the screen. Rime builds up while freezing in a blizzard (about a minute to the maximum), thaws in ~45 s
 * indoors and three times faster by a fire. It also takes over the vanilla powder snow overlay, so freezing in powder
 * snow shows the same frost, tinted by the light instead of glaring white at night.
 */
final class FrostOverlay {
    private static final ResourceLocation TEXTURE = FrostEscalation.id("textures/misc/frost_overlay.png");
    private static final float[] TINT = new float[3];

    /** Rime built up in the blizzard, 0..1 of the configured maximum. */
    private static float rime, rimePrev;
    private static boolean nearHeat;
    /** ticksFrozen hidden from the vanilla camera overlay layer while it renders, or -1. */
    private static int hiddenFrozen = -1;

    private FrostOverlay() {}

    static void tick(@Nullable LocalPlayer player) {
        restore(player);
        if (player == null) {
            rime = rimePrev = 0f;
            return;
        }
        rimePrev = rime;
        if (player.tickCount % 20 == 0) nearHeat = nearHeat(player);
        boolean freezing = player.getTicksFrozen() > 0 && BlizzardFx.intensity() > 0.3f && !player.isCreative() && !player.isSpectator();
        if (freezing && !nearHeat) {
            rime = Math.min(1f, rime + 1f / 1200f);
        } else {
            rime = Math.max(0f, rime - (nearHeat ? 3f : 1f) / 900f);
        }
    }

    static void render(GuiGraphics graphics, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer player = mc.player;
        if (player == null || !ClientConfig.FROST_OVERLAY.get()) return;
        restore(player);
        float pt = delta.getGameTimeDeltaPartialTick(false);
        float cover = coverage(player, pt);
        if (cover <= 0.004f) return;
        int w = graphics.guiWidth();
        int h = graphics.guiHeight();
        // Thin frost is drawn larger than the screen, so it shows in the corners first and creeps inwards.
        float scale = 1f + 0.3f * (1f - Math.min(1f, cover / 0.85f));
        int sw = Math.round(w * scale);
        int sh = Math.round(h * scale);
        BlizzardFx.frostTint(player, pt, TINT);
        RenderSystem.disableDepthTest();
        RenderSystem.depthMask(false);
        RenderSystem.enableBlend();
        RenderSystem.defaultBlendFunc();
        graphics.setColor(TINT[0], TINT[1], TINT[2], Math.min(1f, cover));
        graphics.blit(TEXTURE, (w - sw) / 2, (h - sh) / 2, -90, 0f, 0f, sw, sh, sw, sh);
        RenderSystem.disableBlend();
        RenderSystem.depthMask(true);
        RenderSystem.enableDepthTest();
        graphics.setColor(1f, 1f, 1f, 1f);
    }

    /** Blizzard rime, or vanilla freezing (powder snow, Icy elites) when that is stronger. */
    private static float coverage(LocalPlayer player, float partialTick) {
        float frozen = Math.min(1f, player.getTicksFrozen() / (float) player.getTicksRequiredToFreeze());
        float t = Mth.clamp((frozen - 0.75f) / 0.25f, 0f, 1f);
        float freeze = Math.max(frozen * 0.5f, t * t * (3f - 2f * t));
        float max = ClientConfig.FROST_MAX.get().floatValue();
        return Math.max(Mth.lerp(partialTick, rimePrev, rime) * max, freeze);
    }

    private static boolean nearHeat(LocalPlayer player) {
        BlockPos centre = player.blockPosition();
        for (BlockPos pos : BlockPos.betweenClosed(centre.offset(-3, -2, -3), centre.offset(3, 2, 3))) {
            BlockState state = player.level().getBlockState(pos);
            if (state.is(BlockTags.FIRE) || state.getFluidState().is(FluidTags.LAVA) || state.is(Blocks.MAGMA_BLOCK)) return true;
            if ((state.is(BlockTags.CAMPFIRES) || state.getBlock() instanceof AbstractFurnaceBlock)
                    && state.hasProperty(BlockStateProperties.LIT) && state.getValue(BlockStateProperties.LIT)) return true;
        }
        return false;
    }

    /** Hide ticksFrozen from the vanilla camera overlays so only our frost is drawn. */
    static void onLayerPre(RenderGuiLayerEvent.Pre event) {
        if (!event.getName().equals(VanillaGuiLayers.CAMERA_OVERLAYS) || !ClientConfig.FROST_OVERLAY.get()) return;
        LocalPlayer player = Minecraft.getInstance().player;
        if (player != null && player.getTicksFrozen() > 0) {
            hiddenFrozen = player.getTicksFrozen();
            player.setTicksFrozen(0);
        }
    }

    static void onLayerPost(RenderGuiLayerEvent.Post event) {
        if (event.getName().equals(VanillaGuiLayers.CAMERA_OVERLAYS)) restore(Minecraft.getInstance().player);
    }

    private static void restore(@Nullable LocalPlayer player) {
        if (hiddenFrozen >= 0 && player != null) player.setTicksFrozen(hiddenFrozen);
        hiddenFrozen = -1;
    }
}
