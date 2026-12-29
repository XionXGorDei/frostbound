package dev.frostbound.escalation.client.underfrost;

import com.mojang.blaze3d.systems.RenderSystem;

import dev.frostbound.escalation.underfrost.UnderfrostBlocks;
import dev.frostbound.escalation.underfrost.UnderfrostSounds;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.core.BlockPos;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.client.event.ClientTickEvent;

/**
 * Screen effect while standing in an Underfrost portal: the portal's own icy shimmer fills the screen (vanilla would
 * draw the purple nether portal here), with a glassy trigger sound on entering.
 */
final class PortalOverlay {
    private static float intensity;
    private static float lastIntensity;
    private static boolean wasInside;

    private PortalOverlay() {}

    static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer player = mc.player;
        lastIntensity = intensity;
        if (player == null || mc.level == null) {
            intensity = 0f;
            wasInside = false;
            return;
        }
        boolean inside = touchingPortal(mc.level, player);
        if (inside) {
            if (!wasInside) {
                mc.getSoundManager().play(SimpleSoundInstance.forLocalAmbience(UnderfrostSounds.PORTAL_TRIGGER.get(), 1.0f, 0.5f));
            }
            intensity = Math.min(1f, intensity + 1f / 70f);
        } else {
            intensity = Math.max(0f, intensity - 0.05f);
        }
        wasInside = inside;
    }

    private static boolean touchingPortal(Level level, Entity entity) {
        AABB box = entity.getBoundingBox().deflate(1.0E-3);
        for (BlockPos pos : BlockPos.betweenClosed(BlockPos.containing(box.minX, box.minY, box.minZ), BlockPos.containing(box.maxX, box.maxY, box.maxZ))) {
            if (level.getBlockState(pos).is(UnderfrostBlocks.UNDERFROST_PORTAL.get())) return true;
        }
        return false;
    }

    static void render(GuiGraphics graphics, DeltaTracker delta) {
        float alpha = Mth.lerp(delta.getGameTimeDeltaPartialTick(false), lastIntensity, intensity);
        if (alpha <= 0f) return;
        if (alpha < 1f) {
            alpha *= alpha;
            alpha *= alpha;
            alpha = alpha * 0.8f + 0.2f;
        }
        Minecraft mc = Minecraft.getInstance();
        TextureAtlasSprite sprite = mc.getBlockRenderer().getBlockModelShaper().getParticleIcon(UnderfrostBlocks.UNDERFROST_PORTAL.get().defaultBlockState());
        RenderSystem.disableDepthTest();
        RenderSystem.depthMask(false);
        RenderSystem.enableBlend();
        graphics.setColor(1f, 1f, 1f, alpha);
        graphics.blit(0, 0, -90, graphics.guiWidth(), graphics.guiHeight(), sprite);
        RenderSystem.disableBlend();
        RenderSystem.depthMask(true);
        RenderSystem.enableDepthTest();
        graphics.setColor(1f, 1f, 1f, 1f);
    }
}
