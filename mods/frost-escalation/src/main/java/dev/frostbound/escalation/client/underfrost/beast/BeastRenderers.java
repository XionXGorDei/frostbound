package dev.frostbound.escalation.client.underfrost.beast;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;

import dev.frostbound.escalation.underfrost.beast.Beasts;
import dev.frostbound.escalation.underfrost.beast.ChainedBlaze;
import dev.frostbound.escalation.underfrost.beast.NitrogenSlime;
import dev.frostbound.escalation.underfrost.beast.NitrogenStrider;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.renderer.layer.GeoRenderLayer;

/** Renderers of the Underfrost beasts: model name, head tracking, glow mask, see-through, scale. */
public final class BeastRenderers {
    private BeastRenderers() {}

    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(Beasts.LURKER.get(), ctx -> new BeastRenderer<>(ctx, "lurker", true, true, false, 1.0f));
        event.registerEntityRenderer(Beasts.NITROGEN_SLIME.get(), ctx -> new BeastRenderer<NitrogenSlime>(ctx, "nitrogen_slime", false, true, true, 1.0f) {
            @Override
            public void preRender(PoseStack pose, NitrogenSlime slime, BakedGeoModel model, MultiBufferSource buffers, VertexConsumer buffer,
                                  boolean isReRender, float partialTick, int light, int overlay, int colour) {
                super.preRender(pose, slime, model, buffers, buffer, isReRender, partialTick, light, overlay, colour);
                if (!isReRender) {
                    float s = slime.getSize() * 0.5f;
                    pose.scale(s, s, s);
                }
            }
        });
        event.registerEntityRenderer(Beasts.FROST_SPIRIT.get(), ctx -> new BeastRenderer<>(ctx, "frost_spirit", true, true, true, 0.55f));
        event.registerEntityRenderer(Beasts.EXILE.get(), ctx -> new BeastRenderer<>(ctx, "exile", true, true, false, 1.0f));
        event.registerEntityRenderer(Beasts.NITROGEN_STRIDER.get(), ctx -> new BeastRenderer<NitrogenStrider>(ctx, "nitrogen_strider", false, true, false, 1.0f) {
            @Override
            public void preRender(PoseStack pose, NitrogenStrider strider, BakedGeoModel model, MultiBufferSource buffers, VertexConsumer buffer,
                                  boolean isReRender, float partialTick, int light, int overlay, int colour) {
                model.getBone("saddle").ifPresent(b -> b.setHidden(!strider.isSaddled()));
                super.preRender(pose, strider, model, buffers, buffer, isReRender, partialTick, light, overlay, colour);
            }
        });
        event.registerEntityRenderer(Beasts.CRYO_MITE.get(), ctx -> new BeastRenderer<>(ctx, "cryo_mite", true, true, false, 1.0f));
        event.registerEntityRenderer(Beasts.CHAINED_BLAZE.get(), ChainedBlazeRenderer::new);
        event.registerEntityRenderer(Beasts.OLD_KEEPER.get(), ctx -> new BeastRenderer<>(ctx, "old_keeper", true, true, true, 1.0f));
        event.registerEntityRenderer(Beasts.WINTER_HEART.get(), ctx -> new BeastRenderer<>(ctx, "winter_heart", false, true, false, 1.2f).noDeathTilt());
        event.registerEntityRenderer(Beasts.HEART_GOLEM.get(), ctx -> new BeastRenderer<>(ctx, "heart_golem", true, true, false, 1.2f).noDeathTilt());
    }

    /**
     * The chained blaze burns inside a block of see-through ice. The ice is drawn on its own, after the fire and its glow:
     * drawn together with them it hides the glow behind its front face. Once the blaze has broken free the ice is gone.
     */
    static final class ChainedBlazeRenderer extends BeastRenderer<ChainedBlaze> {
        ChainedBlazeRenderer(EntityRendererProvider.Context ctx) {
            super(ctx, "chained_blaze", false, true, false, 1.0f);
            addRenderLayer(new GeoRenderLayer<>(this) {
                @Override
                public void render(PoseStack pose, ChainedBlaze blaze, BakedGeoModel model, RenderType type, MultiBufferSource buffers,
                                   VertexConsumer buffer, float partialTick, int light, int overlay) {
                    // the ice shatters during break_free (one second), then it is gone
                    if (blaze.freedTicks() > 20) return;
                    RenderType ice = RenderType.entityTranslucent(getTextureResource(blaze));
                    showIce(model, true);
                    getRenderer().reRender(model, pose, buffers, blaze, ice, buffers.getBuffer(ice), partialTick, light, overlay,
                            getRenderer().getRenderColor(blaze, partialTick, light).argbInt());
                    showIce(model, false);
                }
            });
        }

        @Override
        public void preRender(PoseStack pose, ChainedBlaze blaze, BakedGeoModel model, MultiBufferSource buffers, VertexConsumer buffer,
                              boolean isReRender, float partialTick, int light, int overlay, int colour) {
            if (!isReRender) showIce(model, false);
            super.preRender(pose, blaze, model, buffers, buffer, isReRender, partialTick, light, overlay, colour);
        }

        /** Either the ice and its chains alone, or everything but them. */
        private static void showIce(BakedGeoModel model, boolean ice) {
            model.getBone("ice").ifPresent(b -> b.setHidden(!ice));
            model.getBone("core").ifPresent(b -> b.setHidden(ice));
        }
    }
}
