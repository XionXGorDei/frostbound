package dev.frostbound.escalation.underfrost.world;

import com.mojang.serialization.Codec;

import dev.frostbound.escalation.underfrost.UnderfrostBlocks;
import dev.frostbound.escalation.underfrost.block.IcicleBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;

/**
 * A cluster of icicles under a ceiling: mostly short ones, now and then three blocks long. The placement (see
 * underfrost_datagen.py) scans up to a ceiling first, so the origin is an air block right under it.
 */
public class IcicleFeature extends Feature<NoneFeatureConfiguration> {
    public IcicleFeature(Codec<NoneFeatureConfiguration> codec) {
        super(codec);
    }

    @Override
    public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> context) {
        WorldGenLevel level = context.level();
        RandomSource random = context.random();
        BlockPos origin = context.origin();
        int placed = 0;
        int tries = 3 + random.nextInt(7);
        for (int i = 0; i < tries; i++) {
            BlockPos.MutableBlockPos p = origin.offset(random.nextInt(7) - 3, -2, random.nextInt(7) - 3).mutable();
            boolean found = false;
            for (int k = 0; k < 6 && !found; k++) {
                BlockPos above = p.above();
                if (level.isEmptyBlock(p) && level.getBlockState(above).isFaceSturdy(level, above, Direction.DOWN)
                        && !level.getBlockState(above).is(UnderfrostBlocks.ICICLE.get())) {
                    found = true;
                } else {
                    p.move(Direction.UP);
                }
            }
            if (!found) continue;
            int length = 1 + (random.nextFloat() < 0.45f ? 1 : 0) + (random.nextFloat() < 0.25f ? 1 : 0);
            int fits = 0;
            while (fits < length && level.isEmptyBlock(p.below(fits))) fits++;
            if (fits == 0) continue;
            BlockState icicle = UnderfrostBlocks.ICICLE.get().defaultBlockState();
            for (int j = 0; j < fits; j++) {
                IcicleBlock.Part part = j == fits - 1 ? IcicleBlock.Part.TIP : j == 0 ? IcicleBlock.Part.BASE : IcicleBlock.Part.MIDDLE;
                level.setBlock(p.below(j), icicle.setValue(IcicleBlock.PART, part), 2);
            }
            placed++;
        }
        return placed > 0;
    }
}
