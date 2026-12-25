package dev.frostbound.escalation.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.LevelAccessor;

/** The magnolias of Regions Unexplored hang nests on themselves, past the tree decorators. */
@Pseudo
@Mixin(targets = "net.regions_unexplored.world.level.feature.tree.SakuraTreeFeature", remap = false)
public class SakuraTreeFeatureMixin {
    @Inject(method = "placeBeehive", at = @At("HEAD"), cancellable = true, require = 0)
    private void frostescalation$noNests(LevelAccessor level, BlockPos pos, Direction facing, CallbackInfoReturnable<Boolean> cir) {
        cir.setReturnValue(true);
    }
}
