package dev.frostbound.escalation.client.underfrost.beast;

import java.util.function.Predicate;

import javax.annotation.Nullable;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.LivingEntity;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.cache.object.GeoBone;
import software.bernie.geckolib.model.DefaultedEntityGeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.layer.AutoGlowingGeoLayer;
import software.bernie.geckolib.renderer.layer.GeoRenderLayer;

/**
 * One renderer for every beast: the GeckoLib model, texture and animations named after the mob, the glow mask
 * (textures/entity/&lt;mob&gt;_glowmask.png) drawn full bright, see-through rendering for the ghostly ones, and an optional
 * see-through shell (the ice round the chained blaze, the slime's jelly) drawn on its own after everything else: drawn
 * with the rest, its front faces would hide the glow of what is inside.
 */
public class BeastRenderer<T extends LivingEntity & GeoEntity> extends GeoEntityRenderer<T> {
    private final boolean translucent;
    /** Every beast has its own death animation, so none falls onto its side the vanilla way. */
    private boolean deathTilt = false;
    @Nullable
    private String shell;

    public BeastRenderer(EntityRendererProvider.Context ctx, String name, boolean turnsHead, boolean glow, boolean translucent, float scale) {
        super(ctx, new DefaultedEntityGeoModel<>(FrostEscalation.id(name), turnsHead));
        this.translucent = translucent;
        if (glow) addRenderLayer(new AutoGlowingGeoLayer<>(this));
        if (scale != 1.0f) withScale(scale);
    }

    /** Kept for beasts without a death animation: the vanilla fall onto the side. */
    public BeastRenderer<T> deathTilt() {
        this.deathTilt = true;
        return this;
    }

    /** The bone (and everything under it) drawn see-through in a pass of its own, while shown(beast) holds. */
    public BeastRenderer<T> withShell(String bone, Predicate<T> shown) {
        this.shell = bone;
        addRenderLayer(new GeoRenderLayer<>(this) {
            @Override
            public void render(PoseStack pose, T animatable, BakedGeoModel model, RenderType type, MultiBufferSource buffers,
                               VertexConsumer buffer, float partialTick, int light, int overlay) {
                if (!shown.test(animatable)) return;
                RenderType see = RenderType.entityTranslucent(getTextureResource(animatable));
                showShell(model, true);
                getRenderer().reRender(model, pose, buffers, animatable, see, buffers.getBuffer(see), partialTick, light, overlay,
                        getRenderer().getRenderColor(animatable, partialTick, light).argbInt());
                showShell(model, false);
            }
        });
        return this;
    }

    @Override
    public void preRender(PoseStack pose, T animatable, BakedGeoModel model, @Nullable MultiBufferSource buffers, @Nullable VertexConsumer buffer,
                          boolean isReRender, float partialTick, int light, int overlay, int colour) {
        if (shell != null && !isReRender) showShell(model, false);
        super.preRender(pose, animatable, model, buffers, buffer, isReRender, partialTick, light, overlay, colour);
    }

    /** Either the shell alone (its ancestors keep their own cubes hidden) or everything but the shell. */
    private void showShell(BakedGeoModel model, boolean only) {
        for (GeoBone bone : model.topLevelBones()) mark(bone, only, false);
    }

    /** Returns whether the shell is this bone or under it. */
    private boolean mark(GeoBone bone, boolean only, boolean inShell) {
        boolean here = inShell || bone.getName().equals(shell);
        boolean holds = here;
        for (GeoBone child : bone.getChildBones()) holds |= mark(child, only, here);
        if (only) {
            bone.setHidden(!here);
            bone.setChildrenHidden(!holds);
        } else {
            bone.setHidden(here);
        }
        return holds;
    }

    @Override
    protected float getDeathMaxRotation(T animatable) {
        return deathTilt ? super.getDeathMaxRotation(animatable) : 0.0f;
    }

    /** Beasts with a death animation flash red on the killing blow only, not through the whole animation. */
    @Override
    public int getPackedOverlay(T animatable, float u, float partialTick) {
        if (deathTilt) return super.getPackedOverlay(animatable, u, partialTick);
        return OverlayTexture.pack(OverlayTexture.u(u), OverlayTexture.v(animatable.hurtTime > 0));
    }

    @Override
    public RenderType getRenderType(T animatable, ResourceLocation texture, @Nullable MultiBufferSource buffers, float partialTick) {
        return translucent ? RenderType.entityTranslucent(texture) : super.getRenderType(animatable, texture, buffers, partialTick);
    }
}
