package dev.frostbound.escalation.client.underfrost.proto;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;

import dev.frostbound.escalation.underfrost.proto.ProtoMobs;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.BlazeModel;
import net.minecraft.client.model.IronGolemModel;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.Sheets;
import net.minecraft.client.renderer.block.BlockRenderDispatcher;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.GuardianRenderer;
import net.minecraft.client.renderer.entity.IronGolemRenderer;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.PiglinRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.SilverfishRenderer;
import net.minecraft.client.renderer.entity.SlimeRenderer;
import net.minecraft.client.renderer.entity.StriderRenderer;
import net.minecraft.client.renderer.entity.VexRenderer;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.animal.IronGolem;
import net.minecraft.world.entity.monster.Guardian;
import net.minecraft.world.entity.monster.Silverfish;
import net.minecraft.world.entity.monster.Slime;
import net.minecraft.world.entity.monster.Strider;
import net.minecraft.world.entity.monster.Vex;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ChainBlock;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.model.data.ModelData;
import org.joml.Quaternionf;

/** Renderers of the prototype mobs: vanilla models, textures from RecolorTextures, a few extras drawn on top. */
public final class ProtoRenderers {
    private ProtoRenderers() {}

    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(ProtoMobs.NITROGEN_SLIME.get(), NitrogenSlimeRenderer::new);
        event.registerEntityRenderer(ProtoMobs.FROST_SPIRIT.get(), FrostSpiritRenderer::new);
        event.registerEntityRenderer(ProtoMobs.EXILE.get(), ctx -> new ExileRenderer(ctx));
        event.registerEntityRenderer(ProtoMobs.NITROGEN_STRIDER.get(), NitrogenStriderRenderer::new);
        event.registerEntityRenderer(ProtoMobs.LURKER.get(), LurkerRenderer::new);
        event.registerEntityRenderer(ProtoMobs.CRYO_MITE.get(), CryoMiteRenderer::new);
        event.registerEntityRenderer(ProtoMobs.CHAINED_BLAZE.get(), ChainedBlazeRenderer::new);
        event.registerEntityRenderer(ProtoMobs.OLD_KEEPER.get(), ctx -> new GolemRenderer(ctx, RecolorTextures.OLD_KEEPER, 0.72f, false));
        event.registerEntityRenderer(ProtoMobs.HEART_GOLEM.get(), ctx -> new GolemRenderer(ctx, RecolorTextures.HEART_GOLEM, 1.45f, true));
        event.registerEntityRenderer(ProtoMobs.WINTER_HEART.get(), WinterHeartRenderer::new);
    }

    static class NitrogenSlimeRenderer extends SlimeRenderer {
        NitrogenSlimeRenderer(EntityRendererProvider.Context ctx) {
            super(ctx);
        }

        @Override
        public ResourceLocation getTextureLocation(Slime entity) {
            return RecolorTextures.NITROGEN_SLIME;
        }
    }

    /** See-through and glowing: a soul light, not a body. */
    static class FrostSpiritRenderer extends VexRenderer {
        FrostSpiritRenderer(EntityRendererProvider.Context ctx) {
            super(ctx);
        }

        @Override
        public ResourceLocation getTextureLocation(Vex entity) {
            return RecolorTextures.FROST_SPIRIT;
        }

        @Override
        protected RenderType getRenderType(Vex entity, boolean bodyVisible, boolean translucent, boolean glowing) {
            return RenderType.entityTranslucentEmissive(getTextureLocation(entity));
        }
    }

    static class ExileRenderer extends PiglinRenderer {
        private static final ResourceLocation PIGLIN = ResourceLocation.withDefaultNamespace("textures/entity/piglin/piglin.png");

        ExileRenderer(EntityRendererProvider.Context ctx) {
            super(ctx, ModelLayers.PIGLIN, ModelLayers.PIGLIN_INNER_ARMOR, ModelLayers.PIGLIN_OUTER_ARMOR, false);
        }

        @Override
        public ResourceLocation getTextureLocation(Mob entity) {
            return PIGLIN;
        }
    }

    static class NitrogenStriderRenderer extends StriderRenderer {
        NitrogenStriderRenderer(EntityRendererProvider.Context ctx) {
            super(ctx);
        }

        @Override
        public ResourceLocation getTextureLocation(Strider entity) {
            return RecolorTextures.NITROGEN_STRIDER;
        }
    }

    static class LurkerRenderer extends GuardianRenderer {
        LurkerRenderer(EntityRendererProvider.Context ctx) {
            super(ctx);
        }

        @Override
        public ResourceLocation getTextureLocation(Guardian entity) {
            return RecolorTextures.LURKER;
        }
    }

    static class CryoMiteRenderer extends SilverfishRenderer {
        CryoMiteRenderer(EntityRendererProvider.Context ctx) {
            super(ctx);
        }

        @Override
        public ResourceLocation getTextureLocation(Silverfish entity) {
            return RecolorTextures.CRYO_MITE;
        }
    }

    /** A vanilla blaze body inside a block of ice, hung on four chains. */
    static class ChainedBlazeRenderer extends MobRenderer<ProtoMobs.ChainedBlaze, BlazeModel<ProtoMobs.ChainedBlaze>> {
        private static final ResourceLocation BLAZE = ResourceLocation.withDefaultNamespace("textures/entity/blaze.png");

        ChainedBlazeRenderer(EntityRendererProvider.Context ctx) {
            super(ctx, new BlazeModel<>(ctx.bakeLayer(ModelLayers.BLAZE)), 0.5f);
        }

        @Override
        public ResourceLocation getTextureLocation(ProtoMobs.ChainedBlaze entity) {
            return BLAZE;
        }

        @Override
        protected int getBlockLightLevel(ProtoMobs.ChainedBlaze entity, BlockPos pos) {
            return 15;
        }

        @Override
        public void render(ProtoMobs.ChainedBlaze entity, float yaw, float partialTicks, PoseStack pose, MultiBufferSource buffer, int light) {
            super.render(entity, yaw, partialTicks, pose, buffer, light);
            BlockRenderDispatcher blocks = Minecraft.getInstance().getBlockRenderer();
            pose.pushPose();
            pose.translate(-0.66, -0.02, -0.66);
            pose.scale(1.32f, 1.95f, 1.32f);
            blocks.renderSingleBlock(Blocks.ICE.defaultBlockState(), pose, buffer, light, OverlayTexture.NO_OVERLAY, ModelData.EMPTY, Sheets.translucentCullBlockSheet());
            pose.popPose();
            var chain = Blocks.CHAIN.defaultBlockState().setValue(ChainBlock.AXIS, Direction.Axis.Y);
            for (int cx = -1; cx <= 1; cx += 2) {
                for (int cz = -1; cz <= 1; cz += 2) {
                    for (int k = 0; k < 3; k++) {
                        pose.pushPose();
                        pose.translate(cx * 0.6 - 0.5, 1.93 + k, cz * 0.6 - 0.5);
                        blocks.renderSingleBlock(chain, pose, buffer, light, OverlayTexture.NO_OVERLAY, ModelData.EMPTY, Sheets.cutoutBlockSheet());
                        pose.popPose();
                    }
                }
            }
        }
    }

    /** Iron golem shape: the copper keeper (small) or the heart's ice body (big, the heart glowing in its chest). */
    static class GolemRenderer extends IronGolemRenderer {
        private final ResourceLocation texture;
        private final float size;

        GolemRenderer(EntityRendererProvider.Context ctx, ResourceLocation texture, float size, boolean heart) {
            super(ctx);
            this.texture = texture;
            this.size = size;
            this.shadowRadius = 0.7f * size;
            if (heart) addLayer(new HeartGlowLayer(this));
        }

        @Override
        public ResourceLocation getTextureLocation(IronGolem entity) {
            return texture;
        }

        @Override
        protected void scale(IronGolem entity, PoseStack pose, float partialTick) {
            pose.scale(size, size, size);
        }
    }

    static class HeartGlowLayer extends RenderLayer<IronGolem, IronGolemModel<IronGolem>> {
        HeartGlowLayer(RenderLayerParent<IronGolem, IronGolemModel<IronGolem>> parent) {
            super(parent);
        }

        @Override
        public void render(PoseStack pose, MultiBufferSource buffer, int light, IronGolem entity, float limbSwing, float limbSwingAmount,
                           float partialTick, float ageInTicks, float netHeadYaw, float headPitch) {
            VertexConsumer vc = buffer.getBuffer(RenderType.eyes(RecolorTextures.HEART_GOLEM_GLOW));
            getParentModel().renderToBuffer(pose, vc, LightTexture.FULL_BRIGHT, OverlayTexture.NO_OVERLAY);
        }
    }

    /** The crystal heart: end crystal cubes turning inside each other, shards of its shell circling around. */
    static class WinterHeartRenderer extends EntityRenderer<ProtoMobs.WinterHeart> {
        private static final float SIN_45 = (float) Math.sin(Math.PI / 4);
        private final ModelPart glass;
        private final ModelPart cube;

        WinterHeartRenderer(EntityRendererProvider.Context ctx) {
            super(ctx);
            this.shadowRadius = 0.8f;
            ModelPart root = ctx.bakeLayer(ModelLayers.END_CRYSTAL);
            this.glass = root.getChild("glass");
            this.cube = root.getChild("cube");
        }

        @Override
        public void render(ProtoMobs.WinterHeart entity, float yaw, float partialTicks, PoseStack pose, MultiBufferSource buffer, int light) {
            float t = entity.tickCount + partialTicks;
            float spin = t * 2.0f;
            float bob = (float) Math.sin(t * 0.08f) * 0.12f;
            int full = LightTexture.FULL_BRIGHT;
            int overlay = OverlayTexture.NO_OVERLAY;
            VertexConsumer vc = buffer.getBuffer(RenderType.entityTranslucentEmissive(RecolorTextures.WINTER_HEART));
            pose.pushPose();
            pose.translate(0.0, 1.0 + bob, 0.0);
            pose.pushPose();
            pose.scale(3.6f, 3.6f, 3.6f);
            pose.mulPose(Axis.YP.rotationDegrees(spin));
            pose.mulPose(new Quaternionf().setAngleAxis((float) (Math.PI / 3), SIN_45, 0.0f, SIN_45));
            glass.render(pose, vc, full, overlay);
            pose.scale(0.875f, 0.875f, 0.875f);
            pose.mulPose(new Quaternionf().setAngleAxis((float) (Math.PI / 3), SIN_45, 0.0f, SIN_45));
            pose.mulPose(Axis.YP.rotationDegrees(spin));
            glass.render(pose, vc, full, overlay);
            pose.scale(0.875f, 0.875f, 0.875f);
            pose.mulPose(new Quaternionf().setAngleAxis((float) (Math.PI / 3), SIN_45, 0.0f, SIN_45));
            pose.mulPose(Axis.YP.rotationDegrees(spin));
            cube.render(pose, vc, full, overlay);
            pose.popPose();
            for (int i = 0; i < 6; i++) {
                pose.pushPose();
                pose.mulPose(Axis.YP.rotationDegrees(-spin * 0.6f + i * 60f));
                pose.translate(1.9, Math.sin(t * 0.05f + i) * 0.4, 0.0);
                pose.mulPose(Axis.XP.rotationDegrees(spin * 1.5f + i * 40));
                pose.scale(1.0f, 1.3f, 0.7f);
                glass.render(pose, vc, full, overlay);
                pose.popPose();
            }
            pose.popPose();
            super.render(entity, yaw, partialTicks, pose, buffer, light);
        }

        @Override
        public ResourceLocation getTextureLocation(ProtoMobs.WinterHeart entity) {
            return RecolorTextures.WINTER_HEART;
        }
    }
}
