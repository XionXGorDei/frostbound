package dev.frostbound.escalation.client.underfrost;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.underfrost.entity.FrostWraith;
import net.minecraft.client.model.GhastModel;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.layers.EyesLayer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.FastColor;

/**
 * The frost wraith: the vanilla ghast model and texture at half size, tinted ice blue and half transparent, with
 * glowing eyes. Ghast textures are almost white, so a multiply tint keeps all their shading.
 */
final class FrostWraithRenderer extends MobRenderer<FrostWraith, GhastModel<FrostWraith>> {
    private static final ResourceLocation TEXTURE = ResourceLocation.withDefaultNamespace("textures/entity/ghast/ghast.png");
    private static final ResourceLocation SHOOTING = ResourceLocation.withDefaultNamespace("textures/entity/ghast/ghast_shooting.png");
    private static final RenderType EYES = RenderType.eyes(FrostEscalation.id("textures/entity/frost_wraith_eyes.png"));
    /** ARGB multiplier: pale ice blue at ~80% opacity. */
    private static final int TINT = 0xD2B4D8FF;

    FrostWraithRenderer(EntityRendererProvider.Context context) {
        super(context, new TintedGhastModel(context.bakeLayer(ModelLayers.GHAST)), 1.2f);
        addLayer(new EyesLayer<FrostWraith, GhastModel<FrostWraith>>(this) {
            @Override
            public RenderType renderType() {
                return EYES;
            }
        });
    }

    @Override
    public ResourceLocation getTextureLocation(FrostWraith entity) {
        return entity.isCharging() ? SHOOTING : TEXTURE;
    }

    @Override
    protected void scale(FrostWraith entity, PoseStack poseStack, float partialTick) {
        poseStack.scale(2.25f, 2.25f, 2.25f);
    }

    @Override
    protected RenderType getRenderType(FrostWraith entity, boolean bodyVisible, boolean translucent, boolean glowing) {
        if (!bodyVisible && !translucent && !glowing) return null;
        return glowing ? RenderType.outline(getTextureLocation(entity)) : RenderType.entityTranslucent(getTextureLocation(entity));
    }

    private static final class TintedGhastModel extends GhastModel<FrostWraith> {
        TintedGhastModel(ModelPart root) {
            super(root);
        }

        @Override
        public void renderToBuffer(PoseStack poseStack, VertexConsumer buffer, int packedLight, int packedOverlay, int color) {
            super.renderToBuffer(poseStack, buffer, packedLight, packedOverlay, FastColor.ARGB32.multiply(color, TINT));
        }
    }
}
