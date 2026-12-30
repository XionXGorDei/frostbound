package dev.frostbound.escalation.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.SnowLayerBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.feature.SnowAndFreezeFeature;

/** The drifts of ruins and villages stay as deep as they were laid: the last step of world generation puts one layer everywhere. */
@Mixin(SnowAndFreezeFeature.class)
public class SnowAndFreezeFeatureMixin {
    @WrapOperation(method = "place", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/level/biome/Biome;shouldSnow(Lnet/minecraft/world/level/LevelReader;Lnet/minecraft/core/BlockPos;)Z"))
    private boolean frostescalation$keepDrifts(Biome biome, LevelReader level, BlockPos pos, Operation<Boolean> original) {
        BlockState state = level.getBlockState(pos);
        return !(state.is(Blocks.SNOW) && state.getValue(SnowLayerBlock.LAYERS) > 1) && original.call(biome, level, pos);
    }
}
