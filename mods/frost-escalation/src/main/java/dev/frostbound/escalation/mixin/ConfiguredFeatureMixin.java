package dev.frostbound.escalation.mixin;

import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import dev.frostbound.escalation.ruin.SettlementStructure;
import dev.frostbound.escalation.underfrost.world.UnderfrostSiteStructure;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.feature.ConfiguredFeature;
import net.minecraft.world.level.levelgen.feature.Feature;

/**
 * Trees and boulders are placed after structures, and a taiga would bury a village in them (the same for crystal pillars
 * and geysers in the buildings of the Underfrost).
 */
@Mixin(ConfiguredFeature.class)
public class ConfiguredFeatureMixin {
    @Shadow
    @Final
    private Feature<?> feature;

    @Inject(method = "place", at = @At("HEAD"), cancellable = true)
    private void frostescalation$keepSettlementsClear(WorldGenLevel level, ChunkGenerator generator, RandomSource random, BlockPos pos,
                                                      CallbackInfoReturnable<Boolean> cir) {
        if (level instanceof WorldGenRegion region
                && (SettlementStructure.cleared(region, feature, pos, random) || UnderfrostSiteStructure.cleared(region, feature, pos))) {
            cir.setReturnValue(false);
        }
    }
}
