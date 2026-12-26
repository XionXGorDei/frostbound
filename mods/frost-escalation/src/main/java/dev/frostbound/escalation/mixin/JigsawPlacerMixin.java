package dev.frostbound.escalation.mixin;

import java.util.List;

import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.llamalad7.mixinextras.sugar.Local;

import dev.frostbound.escalation.ruin.LimitedPoolElement;
import it.unimi.dsi.fastutil.longs.Long2IntMap;
import it.unimi.dsi.fastutil.longs.Long2IntOpenHashMap;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.LevelHeightAccessor;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.RandomState;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.pools.StructurePoolElement;

/** Lets a jigsaw structure count its own buildings and look at the ground under each, see {@link LimitedPoolElement}. */
@Mixin(targets = "net.minecraft.world.level.levelgen.structure.pools.JigsawPlacement$Placer")
public abstract class JigsawPlacerMixin {
    /** Heights are taken every so many blocks: dozens of houses may be tried on one steep lot, and measuring is slow. */
    @Unique
    private static final int FROSTESCALATION$STEP = 4;

    @Shadow
    @Final
    private List<? super PoolElementStructurePiece> pieces;
    @Shadow
    @Final
    private ChunkGenerator chunkGenerator;
    @Unique
    private final Long2IntMap frostescalation$heights = new Long2IntOpenHashMap();

    @ModifyExpressionValue(method = "tryPlacingChildren", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/level/levelgen/structure/pools/StructureTemplatePool;getShuffledTemplates(Lnet/minecraft/util/RandomSource;)Ljava/util/List;"))
    private List<StructurePoolElement> frostescalation$limit(List<StructurePoolElement> candidates) {
        return LimitedPoolElement.stillWanted(candidates, pieces);
    }

    /** Ground that does not suit a piece counts as taken. */
    @ModifyExpressionValue(method = "tryPlacingChildren", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/phys/shapes/Shapes;joinIsNotEmpty(Lnet/minecraft/world/phys/shapes/VoxelShape;Lnet/minecraft/world/phys/shapes/VoxelShape;Lnet/minecraft/world/phys/shapes/BooleanOp;)Z"))
    private boolean frostescalation$ground(boolean taken, @Local(argsOnly = true) LevelHeightAccessor level, @Local(argsOnly = true) RandomState random,
                                           @Local(ordinal = 1) StructurePoolElement candidate, @Local(ordinal = 3) BoundingBox box) {
        return taken || candidate instanceof LimitedPoolElement e && !e.stands(box, pieces, (x, z) -> frostescalation$height(x, z, level, random));
    }

    @Unique
    private int frostescalation$height(int x, int z, LevelHeightAccessor level, RandomState random) {
        int gridX = Math.floorDiv(x, FROSTESCALATION$STEP) * FROSTESCALATION$STEP;
        int gridZ = Math.floorDiv(z, FROSTESCALATION$STEP) * FROSTESCALATION$STEP;
        return frostescalation$heights.computeIfAbsent(ChunkPos.asLong(gridX, gridZ), k -> chunkGenerator.getFirstOccupiedHeight(gridX, gridZ,
                Heightmap.Types.WORLD_SURFACE_WG, level, random));
    }
}
