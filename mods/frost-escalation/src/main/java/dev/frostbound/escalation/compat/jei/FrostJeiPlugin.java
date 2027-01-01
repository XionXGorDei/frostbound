package dev.frostbound.escalation.compat.jei;

import javax.annotation.Nullable;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.heating.MultiblockGuide;
import mezz.jei.api.IModPlugin;
import mezz.jei.api.JeiPlugin;
import mezz.jei.api.registration.IRecipeCategoryRegistration;
import mezz.jei.api.registration.IRecipeRegistration;
import mezz.jei.api.runtime.IJeiRuntime;
import net.minecraft.resources.ResourceLocation;

/**
 * JEI support: the page "Multiblocks" with every machine of {@link MultiblockGuide}. Only JEI loads this package; the mod
 * compiles against JEI's API and runs without it.
 */
@JeiPlugin
public final class FrostJeiPlugin implements IModPlugin {
    private static final ResourceLocation UID = ResourceLocation.fromNamespaceAndPath(FrostEscalation.MODID, "jei");
    /** For opening recipe pages from the 3D view (a click on a block). */
    @Nullable
    private static IJeiRuntime runtime;

    @Nullable
    static IJeiRuntime runtime() {
        return runtime;
    }

    @Override
    public ResourceLocation getPluginUid() {
        return UID;
    }

    @Override
    public void onRuntimeAvailable(IJeiRuntime jeiRuntime) {
        runtime = jeiRuntime;
    }

    @Override
    public void onRuntimeUnavailable() {
        runtime = null;
    }

    @Override
    public void registerCategories(IRecipeCategoryRegistration registration) {
        registration.addRecipeCategories(new MultiblockCategory(registration.getJeiHelpers().getGuiHelper()));
    }

    @Override
    public void registerRecipes(IRecipeRegistration registration) {
        registration.addRecipes(MultiblockCategory.TYPE, MultiblockGuide.machines());
    }
}
