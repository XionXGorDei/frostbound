package dev.frostbound.escalation.client.underfrost;

import com.mojang.blaze3d.vertex.PoseStack;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.underfrost.entity.FrostSkeleton;
import net.minecraft.client.model.SkeletonModel;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.SkeletonRenderer;
import net.minecraft.client.renderer.entity.layers.EyesLayer;
import net.minecraft.client.renderer.entity.layers.SkeletonClothingLayer;
import net.minecraft.resources.ResourceLocation;

/**
 * The frost skeleton is drawn from the vanilla stray (so it matches whatever the player's resource pack does to
 * strays), scaled up like a wither skeleton, with our ice crust layer on top and glowing cyan eyes.
 */
final class FrostSkeletonRenderer extends SkeletonRenderer<FrostSkeleton> {
    private static final ResourceLocation BASE = ResourceLocation.withDefaultNamespace("textures/entity/skeleton/stray.png");
    private static final ResourceLocation ICE = FrostEscalation.id("textures/entity/frost_skeleton_ice.png");
    private static final RenderType EYES = RenderType.eyes(FrostEscalation.id("textures/entity/frost_skeleton_eyes.png"));

    FrostSkeletonRenderer(EntityRendererProvider.Context context) {
        super(context, ModelLayers.STRAY, ModelLayers.STRAY_INNER_ARMOR, ModelLayers.STRAY_OUTER_ARMOR);
        addLayer(new SkeletonClothingLayer<>(this, context.getModelSet(), ModelLayers.STRAY_OUTER_LAYER, ICE));
        addLayer(new EyesLayer<FrostSkeleton, SkeletonModel<FrostSkeleton>>(this) {
            @Override
            public RenderType renderType() {
                return EYES;
            }
        });
    }

    @Override
    public ResourceLocation getTextureLocation(FrostSkeleton entity) {
        return BASE;
    }

    @Override
    protected void scale(FrostSkeleton entity, PoseStack poseStack, float partialTick) {
        poseStack.scale(1.2f, 1.2f, 1.2f);
    }
}
