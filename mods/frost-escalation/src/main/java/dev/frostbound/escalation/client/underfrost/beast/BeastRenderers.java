package dev.frostbound.escalation.client.underfrost.beast;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;

import dev.frostbound.escalation.underfrost.beast.Beasts;
import dev.frostbound.escalation.underfrost.beast.ChainedBlaze;
import dev.frostbound.escalation.underfrost.beast.NitrogenSlime;
import dev.frostbound.escalation.underfrost.beast.NitrogenStrider;
import net.minecraft.client.renderer.MultiBufferSource;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import software.bernie.geckolib.cache.object.BakedGeoModel;

/** Renderers of the Underfrost beasts: model name, head tracking, glow mask, see-through, scale, shells. */
public final class BeastRenderers {
    private BeastRenderers() {}

    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(Beasts.LURKER.get(), ctx -> new BeastRenderer<>(ctx, "lurker", true, true, false, 1.0f));
        event.registerEntityRenderer(Beasts.NITROGEN_SLIME.get(), ctx -> new BeastRenderer<NitrogenSlime>(ctx, "nitrogen_slime", false, true, false, 1.0f) {
            @Override
            public void preRender(PoseStack pose, NitrogenSlime slime, BakedGeoModel model, MultiBufferSource buffers, VertexConsumer buffer,
                                  boolean isReRender, float partialTick, int light, int overlay, int colour) {
                super.preRender(pose, slime, model, buffers, buffer, isReRender, partialTick, light, overlay, colour);
                if (!isReRender) {
                    float s = slime.getSize() * 0.5f;
                    pose.scale(s, s, s);
                }
            }
        }.withShell("jelly", slime -> true));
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
        event.registerEntityRenderer(Beasts.CHAINED_BLAZE.get(), ctx -> new BeastRenderer<ChainedBlaze>(ctx, "chained_blaze", false, true, false, 1.0f) {
            @Override
            public void preRender(PoseStack pose, ChainedBlaze blaze, BakedGeoModel model, MultiBufferSource buffers, VertexConsumer buffer,
                                  boolean isReRender, float partialTick, int light, int overlay, int colour) {
                super.preRender(pose, blaze, model, buffers, buffer, isReRender, partialTick, light, overlay, colour);
                // the chains fall slack while it breaks free (one second), then they are gone; the stakes stay
                // (after super.preRender, which shows every bone outside the shell again)
                if (!isReRender) model.getBone("chains").ifPresent(b -> b.setHidden(blaze.freedTicks() > 20));
            }
        }.withShell("ice", blaze -> blaze.freedTicks() <= 20));
        event.registerEntityRenderer(Beasts.OLD_KEEPER.get(), ctx -> new BeastRenderer<>(ctx, "old_keeper", true, true, true, 1.0f));
        event.registerEntityRenderer(Beasts.WINTER_HEART.get(), ctx -> new BeastRenderer<>(ctx, "winter_heart", false, true, false, 1.2f));
        event.registerEntityRenderer(Beasts.HEART_GOLEM.get(), ctx -> new BeastRenderer<>(ctx, "heart_golem", true, true, false, 1.0f));
    }
}
