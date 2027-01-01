package dev.frostbound.escalation.compat.jei;

import java.lang.ref.WeakReference;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

import javax.annotation.Nullable;

import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import org.joml.Vector4f;

import com.mojang.blaze3d.platform.InputConstants;
import com.mojang.blaze3d.platform.Lighting;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;

import dev.frostbound.escalation.FrostEscalation;
import mezz.jei.api.constants.VanillaTypes;
import mezz.jei.api.gui.builder.ITooltipBuilder;
import mezz.jei.api.gui.ingredient.IRecipeSlotDrawable;
import mezz.jei.api.gui.inputs.IJeiInputHandler;
import mezz.jei.api.gui.inputs.IJeiUserInput;
import mezz.jei.api.gui.widgets.IRecipeWidget;
import mezz.jei.api.recipe.RecipeIngredientRole;
import mezz.jei.api.runtime.IJeiRuntime;
import net.minecraft.Util;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.navigation.ScreenPosition;
import net.minecraft.client.gui.navigation.ScreenRectangle;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.Sheets;
import net.minecraft.client.renderer.block.BlockRenderDispatcher;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.client.model.data.ModelData;

/**
 * The machine of a {@link MachineModel} drawn from its real block models, with the layer buttons right of it. It turns
 * slowly while the mouse is elsewhere; dragging turns and tilts it. The buttons and the wheel pick a layer: that layer is
 * solid, the ones under it pale, the ones above hidden, and the material slots show how many of each block it takes.
 * Hovering a slot leaves only its blocks solid; hovering a block names it, and a click or R / U on it opens its recipes
 * or uses. One object per shown entry, so each keeps its own layer and angle.
 */
final class MultiblockView implements IRecipeWidget, IJeiInputHandler {
    /** Degrees per second while the mouse is not on the view. */
    private static final float SPIN = 15;
    /** Depth of the model's centre: in front of the page, behind tooltips. */
    private static final float DEPTH = 200;
    private static final float GHOST_ALPHA = 0.3f;
    private static final float GHOST_RED = 0.62f, GHOST_GREEN = 0.82f, GHOST_BLUE = 1f;
    /** The lights of mobs in the world, in the machine's own coordinates. */
    private static final Vector3f LIGHT_0 = new Vector3f(0.2f, 1f, -0.7f).normalize();
    private static final Vector3f LIGHT_1 = new Vector3f(-0.2f, 1f, 0.7f).normalize();
    private static final int ALL_H = 14;
    private static final int CELL_GAP = 1;
    /** Night blue, lighter behind the machine (tools/jei_gui.py). */
    private static final ResourceLocation BACKGROUND =
            ResourceLocation.fromNamespaceAndPath(FrostEscalation.MODID, "textures/gui/jei/multiblock_view.png");
    /** Views by their slots: when JEI resets what the slots show (about once a second), it hands the category only them. */
    private static final Map<IRecipeSlotDrawable, WeakReference<MultiblockView>> BY_SLOT = new WeakHashMap<>();

    private record Slot(IRecipeSlotDrawable slot, MachineModel.Material material, int x, int y) {}

    private final MachineModel model;
    private final List<Slot> slots = new ArrayList<>();
    @Nullable
    private final IRecipeSlotDrawable heartSlot;
    private final Matrix4f camera = new Matrix4f();
    /** 0 = all layers. */
    private int layer;
    private float yaw = 145, pitch = 30;
    private float scale = -1, centreY;
    private long lastFrame;
    /** How far the mouse moved since the press on the view: a short one is a click on a block. */
    private float dragged;
    @Nullable
    private MachineModel.Placed hovered;

    MultiblockView(MachineModel model, List<IRecipeSlotDrawable> recipeSlots) {
        this.model = model;
        IRecipeSlotDrawable heart = null;
        for (IRecipeSlotDrawable slot : recipeSlots) {
            if (slot.getRole() == RecipeIngredientRole.OUTPUT) {
                heart = slot;
                continue;
            }
            ItemStack stack = slot.getItemStacks().findFirst().orElse(ItemStack.EMPTY);
            for (int i = 0; i < model.materials.size(); i++) {
                MachineModel.Material m = model.materials.get(i);
                if (stack.is(m.stack().getItem())) slots.add(new Slot(slot, m, model.slotX(i), model.slotY(i)));
            }
        }
        heartSlot = heart;
        for (Slot s : slots) BY_SLOT.put(s.slot(), new WeakReference<>(this));
    }

    /** JEI has just reset what these slots show: put the counts of the chosen layer back. */
    static void refreshCounts(List<IRecipeSlotDrawable> recipeSlots) {
        for (IRecipeSlotDrawable slot : recipeSlots) {
            WeakReference<MultiblockView> ref = BY_SLOT.get(slot);
            MultiblockView view = ref == null ? null : ref.get();
            if (view != null) {
                view.showCounts();
                return;
            }
        }
    }

    @Override
    public ScreenPosition getPosition() {
        return new ScreenPosition(0, 0);
    }

    @Override
    public void drawWidget(GuiGraphics g, double mouseX, double mouseY) {
        long now = Util.getMillis();
        float dt = lastFrame == 0 ? 0 : Math.min(0.1f, (now - lastFrame) / 1000f);
        lastFrame = now;
        boolean onView = inView(mouseX, mouseY);
        if (!onView) yaw = (yaw + SPIN * dt) % 360;

        Block focus = focusAt(mouseX, mouseY);
        placeCamera(dt);
        hovered = onView && focus == null ? pick(mouseX, mouseY) : null;

        drawViewBackground(g);
        drawMachine(g, focus);
        drawColumn(g, mouseX, mouseY);
        drawSlotMarks(g);
    }

    // ---- the machine

    private void placeCamera(float dt) {
        float targetY = layer == 0 ? (model.minY + model.maxY + 1) / 2f : model.layerY[layer - 1] + 0.5f;
        float height = layer == 0 ? model.maxY - model.minY + 1 : 1;
        double tilt = Math.toRadians(pitch);
        float tall = (float) (height * Math.cos(tilt) + 2 * model.radius * Math.sin(tilt));
        float target = Math.min(32, Math.min(model.viewW * 0.92f / (2 * model.radius), model.viewH * 0.94f / tall));
        if (scale < 0) {
            scale = target;
            centreY = targetY;
        } else {
            float k = 1 - (float) Math.exp(-dt * 10);
            scale += (target - scale) * k;
            centreY += (targetY - centreY) * k;
        }
        camera.identity()
                .translate(model.viewX + model.viewW / 2f, model.viewY + model.viewH / 2f, DEPTH)
                .scale(scale, -scale, scale)
                .rotateX((float) tilt)
                .rotateY((float) Math.toRadians(yaw))
                .translate(-model.centreX, -centreY, -model.centreZ);
    }

    /** 1 solid, between 0 and 1 pale, 0 hidden. */
    private float alphaOf(MachineModel.Placed p, @Nullable Block focus) {
        if (layer > 0 && p.layer() > layer) return 0;
        if (layer > 0 && p.layer() < layer) return GHOST_ALPHA * 0.75f;
        if (focus != null && p.state().getBlock() != focus) return GHOST_ALPHA;
        return 1;
    }

    private void drawMachine(GuiGraphics g, @Nullable Block focus) {
        // the scissor wants screen coordinates; the pose holds where JEI put this entry
        Matrix4f screen = g.pose().last().pose();
        Vector3f a = screen.transformPosition(model.viewX + 1, model.viewY + 1, 0, new Vector3f());
        Vector3f b = screen.transformPosition(model.viewX + model.viewW - 1, model.viewY + model.viewH - 1, 0, new Vector3f());
        g.flush();
        g.enableScissor(Mth.floor(a.x), Mth.floor(a.y), Mth.ceil(b.x), Mth.ceil(b.y));
        PoseStack pose = g.pose();
        pose.pushPose();
        pose.mulPose(camera);
        MultiBufferSource.BufferSource buffers = g.bufferSource();
        BlockRenderDispatcher dispatcher = Minecraft.getInstance().getBlockRenderer();
        // the lights turn with the machine, as in the world: top bright, front and back lighter than the sides
        Matrix3f turn = new Matrix3f().scaling(1, -1, 1).rotateX((float) Math.toRadians(pitch)).rotateY((float) Math.toRadians(yaw));
        RenderSystem.setShaderLights(turn.transform(new Vector3f(LIGHT_0)), turn.transform(new Vector3f(LIGHT_1)));
        for (MachineModel.Placed p : model.blocks) {
            float alpha = alphaOf(p, focus);
            if (alpha <= 0) continue;
            pose.pushPose();
            pose.translate(p.x(), p.y(), p.z());
            drawBlock(dispatcher, p.state(), pose, buffers, alpha);
            pose.popPose();
        }
        if (hovered != null) {
            LevelRenderer.renderLineBox(pose, buffers.getBuffer(RenderType.lines()), hovered.x(), hovered.y(), hovered.z(),
                    hovered.x() + 1, hovered.y() + 1, hovered.z() + 1, 1f, 1f, 1f, 0.9f);
        }
        // the block and line render types switch the depth test on for themselves, so the blocks hide each other
        g.flush();
        Lighting.setupFor3DItems();
        pose.popPose();
        g.disableScissor();
    }

    private static void drawBlock(BlockRenderDispatcher dispatcher, BlockState state, PoseStack pose, MultiBufferSource buffers, float alpha) {
        if (alpha >= 1) {
            dispatcher.renderSingleBlock(state, pose, buffers, LightTexture.FULL_BRIGHT, OverlayTexture.NO_OVERLAY, ModelData.EMPTY, null);
            return;
        }
        BakedModel baked = dispatcher.getBlockModel(state);
        VertexConsumer pale = new Faded(buffers.getBuffer(Sheets.translucentCullBlockSheet()), alpha);
        for (RenderType type : baked.getRenderTypes(state, RandomSource.create(42), ModelData.EMPTY)) {
            dispatcher.getModelRenderer().renderModel(pose.last(), pale, state, baked, GHOST_RED, GHOST_GREEN, GHOST_BLUE,
                    LightTexture.FULL_BRIGHT, OverlayTexture.NO_OVERLAY, ModelData.EMPTY, type);
        }
    }

    /** The nearest solid block under the mouse: a ray from the screen through the model, against each block's cube. */
    @Nullable
    private MachineModel.Placed pick(double mouseX, double mouseY) {
        Matrix4f inverse = new Matrix4f(camera).invert();
        Vector4f origin = inverse.transform(new Vector4f((float) mouseX, (float) mouseY, DEPTH + 1000, 1));
        Vector4f dir = inverse.transform(new Vector4f(0, 0, -1, 0));
        MachineModel.Placed best = null;
        float bestT = Float.MAX_VALUE;
        for (MachineModel.Placed p : model.blocks) {
            if (alphaOf(p, null) < 1) continue;
            float t = hit(origin, dir, p.x(), p.y(), p.z());
            if (t < bestT) {
                bestT = t;
                best = p;
            }
        }
        return best;
    }

    private static float hit(Vector4f o, Vector4f d, int x, int y, int z) {
        float[] from = {o.x, o.y, o.z}, step = {d.x, d.y, d.z}, low = {x, y, z};
        float near = -Float.MAX_VALUE, far = Float.MAX_VALUE;
        for (int i = 0; i < 3; i++) {
            if (Math.abs(step[i]) < 1e-7f) {
                if (from[i] < low[i] || from[i] > low[i] + 1) return Float.MAX_VALUE;
                continue;
            }
            float t1 = (low[i] - from[i]) / step[i], t2 = (low[i] + 1 - from[i]) / step[i];
            near = Math.max(near, Math.min(t1, t2));
            far = Math.min(far, Math.max(t1, t2));
        }
        return far >= Math.max(near, 0) ? near : Float.MAX_VALUE;
    }

    private void drawViewBackground(GuiGraphics g) {
        int x0 = model.viewX, y0 = model.viewY, x1 = x0 + model.viewW, y1 = y0 + model.viewH;
        g.fill(x0, y0, x1, y1, 0xFF373737);
        g.fill(x0 + 1, y0 + 1, x1, y1, 0xFFFFFFFF);
        g.blit(BACKGROUND, x0 + 1, y0 + 1, model.viewW - 2, model.viewH - 2, 0, 0, 128, 128, 128, 128);
    }

    // ---- layers

    private int cellHeight() {
        int free = model.viewH - ALL_H - 3;
        return Mth.clamp((free + CELL_GAP) / model.layers() - CELL_GAP, 3, 17);
    }

    /** Layer 1 sits at the bottom of the view, on the ground, the others above it. */
    private int cellTop(int layer) {
        return model.viewY + model.viewH - layer * (cellHeight() + CELL_GAP) + CELL_GAP;
    }

    /** -1 nothing, 0 the all-layers button, else the layer under the mouse. */
    private int cellAt(double x, double y) {
        if (x < MachineModel.COLUMN_X || x >= MachineModel.WIDTH) return -1;
        if (y >= model.viewY && y < model.viewY + ALL_H) return 0;
        int h = cellHeight();
        for (int k = 1; k <= model.layers(); k++) {
            int top = cellTop(k);
            if (y >= top && y < top + h) return k;
        }
        return -1;
    }

    private void drawColumn(GuiGraphics g, double mouseX, double mouseY) {
        Font font = Minecraft.getInstance().font;
        int x = MachineModel.COLUMN_X, w = MachineModel.COLUMN_W;
        int under = cellAt(mouseX, mouseY);
        drawCell(g, x, model.viewY, w, ALL_H, layer == 0, under == 0);
        int icon = layer == 0 ? 0xFFFFFFFF : 0xFF3A3A3A;
        for (int i = 0; i < 3; i++) {
            int y = model.viewY + 3 + i * 3;
            g.fill(x + 5, y, x + w - 5, y + 2, icon);
        }
        int h = cellHeight();
        for (int k = model.layers(); k >= 1; k--) {
            int top = cellTop(k);
            drawCell(g, x, top, w, h, layer == k, under == k);
            if (h >= 9) {
                String s = Integer.toString(k);
                g.drawString(font, s, x + (w - font.width(s) + 1) / 2, top + (h - 7) / 2, layer == k ? 0xFFFFFFFF : 0xFF3A3A3A, false);
            }
        }
    }

    /** A raised grey button; the chosen one is pressed in and ice blue. */
    private static void drawCell(GuiGraphics g, int x, int y, int w, int h, boolean chosen, boolean under) {
        int fill = chosen ? 0xFF3A7FC0 : under ? 0xFFB4B4B4 : 0xFF9C9C9C;
        int topLeft = chosen ? 0xFF22507A : 0xFFE6E6E6;
        int bottomRight = chosen ? 0xFF7DB8EA : 0xFF555555;
        g.fill(x, y, x + w, y + h, fill);
        g.fill(x, y, x + w - 1, y + 1, topLeft);
        g.fill(x, y, x + 1, y + h - 1, topLeft);
        g.fill(x + 1, y + h - 1, x + w, y + h, bottomRight);
        g.fill(x + w - 1, y + 1, x + w, y + h, bottomRight);
    }

    private void setLayer(int layer) {
        if (layer == this.layer) return;
        this.layer = layer;
        showCounts();
    }

    /** All layers: the totals; one layer: how many of each block it takes (a block it does not take shows no number). */
    private void showCounts() {
        for (Slot s : slots) {
            s.slot().clearDisplayOverrides();
            if (layer > 0) {
                int n = s.material().perLayer()[layer - 1];
                s.slot().createDisplayOverrides().addItemStack(s.material().stack().copyWithCount(Math.max(1, n)));
            }
        }
    }

    /** Slots of blocks the chosen layer does not take are washed out; the slot of the hovered block lights up. */
    private void drawSlotMarks(GuiGraphics g) {
        if (layer > 0) {
            g.pose().pushPose();
            g.pose().translate(0, 0, 250);
            for (Slot s : slots) {
                if (s.material().perLayer()[layer - 1] == 0) g.fill(s.x(), s.y(), s.x() + 16, s.y() + 16, 0xB4C6C6C6);
            }
            g.pose().popPose();
        }
        if (hovered != null) {
            if (hovered.heart()) {
                if (heartSlot != null) heartSlot.drawHighlight(g, 0x80FFFFFF);
            } else {
                for (Slot s : slots) if (s.material().block() == hovered.state().getBlock()) s.slot().drawHighlight(g, 0x80FFFFFF);
            }
        }
    }

    // ---- mouse

    private boolean inView(double x, double y) {
        return x >= model.viewX && x < model.viewX + model.viewW && y >= model.viewY && y < model.viewY + model.viewH;
    }

    /** The block of the slot under the mouse: those stay solid in the view. A washed-out slot (not in this layer) changes nothing. */
    @Nullable
    private Block focusAt(double x, double y) {
        if (heartSlot != null && heartSlot.isMouseOver(x, y)) {
            return layer == 0 || model.blocks.stream().anyMatch(p -> p.heart() && p.layer() == layer) ? model.machine.heart().get() : null;
        }
        for (Slot s : slots) {
            if (s.slot().isMouseOver(x, y)) return layer == 0 || s.material().perLayer()[layer - 1] > 0 ? s.material().block() : null;
        }
        return null;
    }

    @Override
    public void getTooltip(ITooltipBuilder tooltip, double mouseX, double mouseY) {
        int cell = cellAt(mouseX, mouseY);
        if (cell == 0) {
            tooltip.add(Component.translatable("jei.frostescalation.multiblocks.all"));
        } else if (cell > 0) {
            tooltip.add(Component.translatable("jei.frostescalation.multiblocks.layer", cell));
        } else if (hovered != null && inView(mouseX, mouseY)) {
            tooltip.add(hovered.state().getBlock().getName());
        }
    }

    @Override
    public ScreenRectangle getArea() {
        return new ScreenRectangle(model.viewX, model.viewY, MachineModel.WIDTH - model.viewX, model.viewH);
    }

    /** JEI asks twice: on press ({@code isSimulate}) and on release, where the action happens. */
    @Override
    public boolean handleInput(double mouseX, double mouseY, IJeiUserInput input) {
        double x = mouseX + model.viewX, y = mouseY + model.viewY;
        InputConstants.Key key = input.getKey();
        if (key.getType() == InputConstants.Type.MOUSE) {
            int cell = cellAt(x, y);
            if (cell >= 0 && key.getValue() == InputConstants.MOUSE_BUTTON_LEFT) {
                if (!input.isSimulate() && cell != layer) {
                    setLayer(cell);
                    Minecraft.getInstance().getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1f));
                }
                return true;
            }
            if (!inView(x, y)) return false;
            if (input.isSimulate()) {
                dragged = 0;
            } else if (dragged < 4 && hovered != null) {
                // a click that did not turn the machine: like a click on a slot, left shows recipes, right shows uses
                show(hovered, key.getValue() == InputConstants.MOUSE_BUTTON_RIGHT ? RecipeIngredientRole.INPUT : RecipeIngredientRole.OUTPUT);
            }
            return true;
        }
        // R and U over a block, as over a slot
        IJeiRuntime runtime = FrostJeiPlugin.runtime();
        if (runtime == null || hovered == null || !inView(x, y)) return false;
        RecipeIngredientRole role = input.is(runtime.getKeyMappings().getShowRecipe()) ? RecipeIngredientRole.OUTPUT
                : input.is(runtime.getKeyMappings().getShowUses()) ? RecipeIngredientRole.INPUT : null;
        if (role == null) return false;
        if (!input.isSimulate()) show(hovered, role);
        return true;
    }

    private static void show(MachineModel.Placed block, RecipeIngredientRole role) {
        IJeiRuntime runtime = FrostJeiPlugin.runtime();
        ItemStack stack = new ItemStack(block.state().getBlock());
        if (runtime == null || stack.isEmpty()) return;
        runtime.getGuiRuntime().getRecipesGui().show(runtime.getJeiHelpers().getFocusFactory().createFocus(role, VanillaTypes.ITEM_STACK, stack));
    }

    @Override
    public boolean handleMouseDragged(double mouseX, double mouseY, InputConstants.Key key, double dragX, double dragY) {
        if (key.getValue() != InputConstants.MOUSE_BUTTON_LEFT || !inView(mouseX + model.viewX, mouseY + model.viewY)) return false;
        dragged += (float) (Math.abs(dragX) + Math.abs(dragY));
        yaw = (yaw + (float) dragX * 1.6f) % 360;
        pitch = Mth.clamp(pitch + (float) dragY * 1.2f, 5, 85);
        return true;
    }

    /** The wheel walks the column: 1 at the bottom up to the top layer, then all layers. */
    @Override
    public boolean handleMouseScrolled(double mouseX, double mouseY, double scrollX, double scrollY) {
        if (scrollY == 0) return false;
        int top = model.layers() + 1;
        int at = layer == 0 ? top : layer;
        at = Mth.clamp(at + (scrollY > 0 ? 1 : -1), 1, top);
        setLayer(at == top ? 0 : at);
        return true;
    }

    /** Vertices with their alpha scaled: the pale layers and blocks. */
    private record Faded(VertexConsumer inner, float alpha) implements VertexConsumer {
        @Override
        public VertexConsumer addVertex(float x, float y, float z) {
            inner.addVertex(x, y, z);
            return this;
        }

        @Override
        public VertexConsumer setColor(int red, int green, int blue, int a) {
            inner.setColor(red, green, blue, (int) (a * alpha));
            return this;
        }

        @Override
        public VertexConsumer setUv(float u, float v) {
            inner.setUv(u, v);
            return this;
        }

        @Override
        public VertexConsumer setUv1(int u, int v) {
            inner.setUv1(u, v);
            return this;
        }

        @Override
        public VertexConsumer setUv2(int u, int v) {
            inner.setUv2(u, v);
            return this;
        }

        @Override
        public VertexConsumer setNormal(float x, float y, float z) {
            inner.setNormal(x, y, z);
            return this;
        }

        @Override
        public void addVertex(float x, float y, float z, int colour, float u, float v, int overlay, int light, float nx, float ny, float nz) {
            int a = (int) ((colour >>> 24) * alpha);
            inner.addVertex(x, y, z, (a << 24) | (colour & 0xFFFFFF), u, v, overlay, light, nx, ny, nz);
        }
    }
}
