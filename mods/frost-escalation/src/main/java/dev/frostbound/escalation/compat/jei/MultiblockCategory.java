package dev.frostbound.escalation.compat.jei;

import java.util.List;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.furnace.Furnaces;
import dev.frostbound.escalation.heating.MultiblockGuide;
import mezz.jei.api.gui.builder.IRecipeLayoutBuilder;
import mezz.jei.api.gui.drawable.IDrawable;
import mezz.jei.api.gui.ingredient.IRecipeSlotDrawable;
import mezz.jei.api.gui.ingredient.IRecipeSlotsView;
import mezz.jei.api.gui.widgets.IRecipeExtrasBuilder;
import mezz.jei.api.helpers.IGuiHelper;
import mezz.jei.api.recipe.IFocusGroup;
import mezz.jei.api.recipe.RecipeIngredientRole;
import mezz.jei.api.recipe.RecipeType;
import mezz.jei.api.recipe.category.IRecipeCategory;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

/**
 * The page "Multiblocks": one entry per machine of {@link MultiblockGuide}. Name, tier and one line on top; the heart in the
 * big slot (R and U on it open the entry), the blocks to build from under it, the turning machine and the layer buttons
 * right of them ({@link MultiblockView}).
 */
final class MultiblockCategory implements IRecipeCategory<MultiblockGuide.Machine> {
    static final RecipeType<MultiblockGuide.Machine> TYPE =
            RecipeType.create(FrostEscalation.MODID, "multiblocks", MultiblockGuide.Machine.class);
    private static final int TITLE_COLOUR = 0xFF404040;
    private static final int LINE_COLOUR = 0xFF6E6E6E;

    private final IDrawable icon;

    MultiblockCategory(IGuiHelper gui) {
        icon = gui.createDrawableItemLike(Furnaces.HEART_ITEM.get());
    }

    @Override
    public RecipeType<MultiblockGuide.Machine> getRecipeType() {
        return TYPE;
    }

    @Override
    public Component getTitle() {
        return Component.translatable("jei.frostescalation.multiblocks");
    }

    @Override
    public int getWidth() {
        return MachineModel.WIDTH;
    }

    @Override
    public int getHeight() {
        return MachineModel.HEIGHT;
    }

    @Override
    public IDrawable getIcon() {
        return icon;
    }

    @Override
    public void setRecipe(IRecipeLayoutBuilder builder, MultiblockGuide.Machine machine, IFocusGroup focuses) {
        MachineModel model = MachineModel.of(machine);
        ItemStack heart = new ItemStack(machine.heart().get());
        // the heart is what the entry makes (R) and also goes into it (U)
        builder.addOutputSlot(model.heartSlotX(), model.heartSlotY()).setOutputSlotBackground().addItemStack(heart);
        builder.addInvisibleIngredients(RecipeIngredientRole.INPUT).addItemStack(heart);
        for (int i = 0; i < model.materials.size(); i++) {
            builder.addInputSlot(model.slotX(i), model.slotY(i)).setStandardSlotBackground().addItemStack(model.materials.get(i).stack());
        }
    }

    @Override
    public void createRecipeExtras(IRecipeExtrasBuilder builder, MultiblockGuide.Machine machine, IFocusGroup focuses) {
        MultiblockView view = new MultiblockView(MachineModel.of(machine), builder.getRecipeSlots().getSlots());
        builder.addWidget(view);
        builder.addInputHandler(view);
    }

    /** JEI clears the slot overrides about once a second (it cycles ingredients): the layer counts go back on. */
    @Override
    public void onDisplayedIngredientsUpdate(MultiblockGuide.Machine machine, List<IRecipeSlotDrawable> recipeSlots, IFocusGroup focuses) {
        MultiblockView.refreshCounts(recipeSlots);
    }

    @Override
    public void draw(MultiblockGuide.Machine machine, IRecipeSlotsView slots, GuiGraphics g, double mouseX, double mouseY) {
        Font font = Minecraft.getInstance().font;
        Component name = machine.name();
        g.drawString(font, name, 0, 1, TITLE_COLOUR, false);
        if (machine.tier() > 0) {
            String numeral = roman(machine.tier());
            int x = font.width(name) + 4, w = font.width(numeral) + 5;
            g.fill(x, 0, x + w, 10, tierColour(machine.tier()));
            g.fill(x, 0, x + w, 1, 0x40FFFFFF);
            g.drawString(font, numeral, x + 3, 1, 0xFFFFFFFF, false);
        }
        g.drawString(font, machine.description(), 0, 11, LINE_COLOUR, false);
    }

    /** Not a recipe of the recipe manager: the leading slash tells JEI so. Bookmarks find the entry by it. */
    @Override
    public ResourceLocation getRegistryName(MultiblockGuide.Machine machine) {
        return ResourceLocation.fromNamespaceAndPath(machine.id().getNamespace(), "/multiblock/" + machine.id().getPath());
    }

    /** Rust, brass, blued steel: the looks of furnaces I, II and III; further tiers slate grey. */
    private static int tierColour(int tier) {
        return switch (tier) {
            case 1 -> 0xFFA85A2A;
            case 2 -> 0xFFA8842A;
            case 3 -> 0xFF3A7FC0;
            default -> 0xFF5F6B78;
        };
    }

    private static String roman(int n) {
        int[] values = {1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1};
        String[] digits = {"M", "CM", "D", "CD", "C", "XC", "L", "XL", "X", "IX", "V", "IV", "I"};
        StringBuilder s = new StringBuilder();
        for (int i = 0; i < values.length; i++) {
            while (n >= values[i]) {
                s.append(digits[i]);
                n -= values[i];
            }
        }
        return s.toString();
    }
}
