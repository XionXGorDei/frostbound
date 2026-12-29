package dev.frostbound.escalation.mixin;

import java.util.Map;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

import it.unimi.dsi.fastutil.longs.Long2BooleanMap;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureCheck;

/**
 * Its cache of "could this structure start in this never generated chunk". The background ruin search fills it with the
 * answers it worked out on a worker thread, so the vanilla check on the server thread does not run the site check again.
 */
@Mixin(StructureCheck.class)
public interface StructureCheckAccessor {
    @Accessor("featureChecks")
    Map<Structure, Long2BooleanMap> frostescalation$featureChecks();
}
