package dev.frostbound.escalation.ruin;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.function.IntBinaryOperator;

import com.mojang.datafixers.util.Either;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.core.Holder;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.pools.SinglePoolElement;
import net.minecraft.world.level.levelgen.structure.pools.StructurePoolElement;
import net.minecraft.world.level.levelgen.structure.pools.StructurePoolElementType;
import net.minecraft.world.level.levelgen.structure.pools.StructureTemplatePool;
import net.minecraft.world.level.levelgen.structure.templatesystem.LiquidSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessorList;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;

/**
 * A building of which a village has only so many: vanilla pools know weights and nothing else, and happily put three
 * smithies in one street. `kind` is what is counted over the whole village (several templates may share one), `max` is the
 * most it gets, and while there are fewer than `min` this kind goes to the next free lot before anything else. Villages do
 * not climb mountains either: nothing stands more than `max_rise` blocks above or below the first piece, nor where the ground
 * at one of its corners is more than `max_slope` blocks off its own floor.
 */
public class LimitedPoolElement extends SinglePoolElement {
    private static final int ANY = 1024;
    public static final MapCodec<LimitedPoolElement> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            templateCodec(), processorsCodec(), projectionCodec(), overrideLiquidSettingsCodec(),
            Codec.STRING.fieldOf("kind").forGetter(e -> e.kind),
            Codec.intRange(1, 64).optionalFieldOf("max", 1).forGetter(e -> e.max),
            Codec.intRange(0, 64).optionalFieldOf("min", 0).forGetter(e -> e.min),
            Codec.intRange(0, ANY).optionalFieldOf("max_rise", ANY).forGetter(e -> e.maxRise),
            Codec.intRange(0, ANY).optionalFieldOf("max_slope", ANY).forGetter(e -> e.maxSlope)
    ).apply(i, LimitedPoolElement::new));

    private final String kind;
    private final int max;
    private final int min;
    private final int maxRise;
    private final int maxSlope;

    protected LimitedPoolElement(Either<ResourceLocation, StructureTemplate> template, Holder<StructureProcessorList> processors,
                                 StructureTemplatePool.Projection projection, Optional<LiquidSettings> overrideLiquidSettings,
                                 String kind, int max, int min, int maxRise, int maxSlope) {
        super(template, processors, projection, overrideLiquidSettings);
        this.kind = kind;
        this.max = max;
        this.min = min;
        this.maxRise = maxRise;
        this.maxSlope = maxSlope;
    }

    @Override
    public StructurePoolElementType<?> getType() {
        return ModStructures.LIMITED.get();
    }

    @Override
    public String toString() {
        return "Limited[" + template + ", " + kind + " " + min + ".." + max + "]";
    }

    /**
     * What a jigsaw may still try, in this order, given the pieces the structure has so far. A pool lists an element once
     * per point of weight; one that did not fit will not fit the second time, so repeats go as well.
     */
    public static List<StructurePoolElement> stillWanted(List<StructurePoolElement> candidates, List<?> pieces) {
        if (candidates.stream().noneMatch(LimitedPoolElement.class::isInstance)) return candidates;
        Map<String, Integer> built = new HashMap<>();
        for (Object piece : pieces) {
            if (piece instanceof PoolElementStructurePiece p && p.getElement() instanceof LimitedPoolElement e) built.merge(e.kind, 1, Integer::sum);
        }
        LinkedHashSet<StructurePoolElement> first = new LinkedHashSet<>();
        LinkedHashSet<StructurePoolElement> rest = new LinkedHashSet<>();
        for (StructurePoolElement candidate : candidates) {
            int count = candidate instanceof LimitedPoolElement e ? built.getOrDefault(e.kind, 0) : 0;
            if (!(candidate instanceof LimitedPoolElement e)) rest.add(candidate);
            else if (count < e.min) first.add(candidate);
            else if (count < e.max) rest.add(candidate);
        }
        first.addAll(rest);
        return new ArrayList<>(first);
    }

    /** Whether this may fill `box`; `ground` tells the height of the top block at x, z. */
    public boolean stands(BoundingBox box, List<?> pieces, IntBinaryOperator ground) {
        if (pieces.getFirst() instanceof StructurePiece start && Math.abs(box.minY() - start.getBoundingBox().minY()) > maxRise) return false;
        return maxSlope == ANY || level(box.minX(), box.minZ(), box, ground) && level(box.maxX(), box.minZ(), box, ground)
                && level(box.minX(), box.maxZ(), box, ground) && level(box.maxX(), box.maxZ(), box, ground);
    }

    private boolean level(int x, int z, BoundingBox box, IntBinaryOperator ground) {
        return Math.abs(ground.applyAsInt(x, z) - box.minY()) <= maxSlope;
    }
}
