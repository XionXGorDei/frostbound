package dev.frostbound.escalation.client.underfrost.beast;

import javax.annotation.Nullable;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.LivingEntity;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.model.DefaultedEntityGeoModel;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import software.bernie.geckolib.renderer.layer.AutoGlowingGeoLayer;

/**
 * One renderer for every beast: the GeckoLib model, texture and animations named after the mob, the glow mask
 * (textures/entity/&lt;mob&gt;_glowmask.png) drawn full bright, and see-through rendering for the icy and ghostly ones.
 */
public class BeastRenderer<T extends LivingEntity & GeoEntity> extends GeoEntityRenderer<T> {
    private final boolean translucent;

    public BeastRenderer(EntityRendererProvider.Context ctx, String name, boolean turnsHead, boolean glow, boolean translucent, float scale) {
        super(ctx, new DefaultedEntityGeoModel<>(FrostEscalation.id(name), turnsHead));
        this.translucent = translucent;
        if (glow) addRenderLayer(new AutoGlowingGeoLayer<>(this));
        if (scale != 1.0f) withScale(scale);
    }

    @Override
    public RenderType getRenderType(T animatable, ResourceLocation texture, @Nullable MultiBufferSource buffers, float partialTick) {
        return translucent ? RenderType.entityTranslucent(texture) : super.getRenderType(animatable, texture, buffers, partialTick);
    }
}
