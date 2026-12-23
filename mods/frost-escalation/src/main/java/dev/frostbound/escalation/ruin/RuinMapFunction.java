package dev.frostbound.escalation.ruin;

import java.util.List;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.HolderSet;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.MapItem;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.saveddata.maps.MapDecorationType;
import net.minecraft.world.level.saveddata.maps.MapDecorationTypes;
import net.minecraft.world.level.saveddata.maps.MapItemSavedData;
import net.minecraft.world.level.storage.loot.LootContext;
import net.minecraft.world.level.storage.loot.functions.LootItemConditionalFunction;
import net.minecraft.world.level.storage.loot.functions.LootItemFunctionType;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.level.storage.loot.predicates.LootItemCondition;
import net.minecraft.world.phys.Vec3;

/**
 * Turns an empty map into a map to the nearest ruin from the destination tag that nobody has found yet and no other
 * map points to. Like minecraft:exploration_map, but with the band-aware search of RuinLocator, so a chest never
 * stalls the server looking for a ruin that is not there. Without a result the empty map stays as it is.
 */
public class RuinMapFunction extends LootItemConditionalFunction {
    public static final MapCodec<RuinMapFunction> CODEC = RecordCodecBuilder.mapCodec(i -> commonFields(i).and(i.group(
            TagKey.codec(Registries.STRUCTURE).fieldOf("destination").forGetter(f -> f.destination),
            MapDecorationType.CODEC.optionalFieldOf("decoration", MapDecorationTypes.RED_X).forGetter(f -> f.decoration),
            Codec.BYTE.optionalFieldOf("zoom", (byte) 2).forGetter(f -> f.zoom),
            Codec.intRange(1, 32).optionalFieldOf("search_radius", 8).forGetter(f -> f.searchRadius)
    )).apply(i, RuinMapFunction::new));

    private final TagKey<Structure> destination;
    private final Holder<MapDecorationType> decoration;
    private final byte zoom;
    private final int searchRadius;

    public RuinMapFunction(List<LootItemCondition> conditions, TagKey<Structure> destination, Holder<MapDecorationType> decoration,
                           byte zoom, int searchRadius) {
        super(conditions);
        this.destination = destination;
        this.decoration = decoration;
        this.zoom = zoom;
        this.searchRadius = searchRadius;
    }

    @Override
    public LootItemFunctionType<RuinMapFunction> getType() {
        return ModLoot.RUIN_MAP.get();
    }

    @Override
    protected ItemStack run(ItemStack stack, LootContext context) {
        if (!stack.is(Items.MAP)) return stack;
        Vec3 origin = context.getParamOrNull(LootContextParams.ORIGIN);
        if (origin == null) return stack;
        ServerLevel level = context.getLevel();
        HolderSet<Structure> targets = level.registryAccess().registryOrThrow(Registries.STRUCTURE).getTag(destination).orElse(null);
        if (targets == null) return stack;
        RuinLocator.Hit hit = RuinLocator.find(level, targets, BlockPos.containing(origin), searchRadius, true);
        if (hit == null) return stack;
        BlockPos target = hit.centre();
        ItemStack map = MapItem.create(level, target.getX(), target.getZ(), zoom, true, true);
        MapItem.renderBiomePreviewMap(level, map);
        MapItemSavedData.addTargetDecoration(map, target, "+", decoration);
        return map;
    }
}
