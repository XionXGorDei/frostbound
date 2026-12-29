package dev.frostbound.escalation.mixin.villager;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

import com.llamalad7.mixinextras.injector.wrapoperation.Operation;
import com.llamalad7.mixinextras.injector.wrapoperation.WrapOperation;
import com.llamalad7.mixinextras.sugar.Local;

import dev.frostbound.escalation.villager.WinterTypes;
import net.minecraft.core.Holder;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.entity.npc.VillagerType;
import net.minecraft.world.level.biome.Biome;

/**
 * Newborns take the type of a parent where vanilla gives them the biome's (WinterTypes.forChild), so a taiga village
 * on the edge of the tundra keeps its people. NeoForge fires no BabyEntitySpawnEvent for villagers.
 */
@Mixin(Villager.class)
public abstract class VillagerBreedMixin {
    @WrapOperation(method = "getBreedOffspring(Lnet/minecraft/server/level/ServerLevel;Lnet/minecraft/world/entity/AgeableMob;)Lnet/minecraft/world/entity/npc/Villager;",
            at = @At(value = "INVOKE", target = "Lnet/minecraft/world/entity/npc/VillagerType;byBiome(Lnet/minecraft/core/Holder;)Lnet/minecraft/world/entity/npc/VillagerType;"))
    private VillagerType frostescalation$parentType(Holder<Biome> biome, Operation<VillagerType> original,
            @Local(argsOnly = true) AgeableMob partner) {
        Villager self = (Villager) (Object) this;
        VillagerType own = self.getVillagerData().getType();
        VillagerType other = partner instanceof Villager villager ? villager.getVillagerData().getType() : own;
        return WinterTypes.forChild(own, other, self.getRandom(), () -> original.call(biome));
    }
}
