package dev.frostbound.escalation.mixin.villager;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

import com.llamalad7.mixinextras.injector.ModifyReturnValue;
import com.llamalad7.mixinextras.sugar.Local;

import dev.frostbound.escalation.villager.WinterTypes;
import net.minecraft.core.Holder;
import net.minecraft.world.entity.npc.VillagerType;
import net.minecraft.world.level.biome.Biome;

/**
 * Newborn, cured and spawned villagers get a winter type in every biome. Lithostitched also rewrites the result of
 * byBiome (its has_villager_type tags give Regions Unexplored taigas to minecraft:taiga); the higher priority applies
 * this mixin after it, so ours is the last word.
 */
@Mixin(value = VillagerType.class, priority = 1500)
public class VillagerTypeMixin {
    @ModifyReturnValue(method = "byBiome", at = @At("RETURN"))
    private static VillagerType frostescalation$winterType(VillagerType original, @Local(argsOnly = true) Holder<Biome> biome) {
        return WinterTypes.forBiome(biome, original);
    }
}
