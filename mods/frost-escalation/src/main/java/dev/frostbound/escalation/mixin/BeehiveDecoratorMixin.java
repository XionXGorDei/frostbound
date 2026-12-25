package dev.frostbound.escalation.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.world.level.levelgen.feature.treedecorators.BeehiveDecorator;
import net.minecraft.world.level.levelgen.feature.treedecorators.TreeDecorator;

/** No bees in the winter: trees of every mod, saplings included, grow without nests. */
@Mixin(BeehiveDecorator.class)
public class BeehiveDecoratorMixin {
    @Inject(method = "place", at = @At("HEAD"), cancellable = true)
    private void frostescalation$noNests(TreeDecorator.Context context, CallbackInfo ci) {
        ci.cancel();
    }
}
