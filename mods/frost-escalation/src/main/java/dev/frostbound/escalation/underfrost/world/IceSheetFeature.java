package dev.frostbound.escalation.underfrost.world;

import com.mojang.serialization.Codec;

import dev.frostbound.escalation.underfrost.Underfrost;
import dev.frostbound.escalation.underfrost.UnderfrostBlocks;
import dev.frostbound.escalation.underfrost.UnderfrostFluids;
import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.LegacyRandomSource;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;
import net.minecraft.world.level.levelgen.synth.SimplexNoise;
import net.minecraft.world.level.material.FluidState;

/**
 * The frozen surface of the ice hummocks: thick floes of packed ice (safe, partly snowed over), thin ice between them
 * (cracks under you, see ThinIceBlock), open leads of nitrogen, and pressure ridges where floes pushed into each other.
 * Runs once per chunk and only touches its own 16x16 columns at the nitrogen surface, so chunk borders line up.
 */
public class IceSheetFeature extends Feature<NoneFeatureConfiguration> {
    private static long seed = Long.MIN_VALUE;
    private static SimplexNoise floes;
    private static SimplexNoise detail;
    private static SimplexNoise ridges;

    public IceSheetFeature(Codec<NoneFeatureConfiguration> codec) {
        super(codec);
    }

    private static synchronized void noises(long worldSeed) {
        if (seed == worldSeed && floes != null) return;
        RandomSource random = new LegacyRandomSource(worldSeed ^ 0x5EA1CE5L);
        floes = new SimplexNoise(random);
        detail = new SimplexNoise(random);
        ridges = new SimplexNoise(random);
        seed = worldSeed;
    }

    @Override
    public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> context) {
        WorldGenLevel level = context.level();
        RandomSource random = context.random();
        noises(level.getSeed());
        int x0 = context.origin().getX() & ~15;
        int z0 = context.origin().getZ() & ~15;
        int y = context.chunkGenerator().getSeaLevel() - 1;
        BlockState thin = UnderfrostBlocks.THIN_ICE.get().defaultBlockState();
        BlockState packed = Blocks.PACKED_ICE.defaultBlockState();
        BlockState blue = Blocks.BLUE_ICE.defaultBlockState();
        BlockState snow = Blocks.SNOW_BLOCK.defaultBlockState();
        boolean any = false;
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int dx = 0; dx < 16; dx++) {
            for (int dz = 0; dz < 16; dz++) {
                int x = x0 + dx;
                int z = z0 + dz;
                p.set(x, y, z);
                FluidState fluid = level.getFluidState(p);
                if (!fluid.isSource() || fluid.getFluidType() != UnderfrostFluids.NITROGEN_TYPE.get()) continue;
                if (!level.isEmptyBlock(p.above()) || !level.getBiome(p).is(Underfrost.ICE_HUMMOCKS)) continue;
                double floe = floes.getValue(x / 30.0, z / 30.0) + 0.4 * detail.getValue(x / 9.0, z / 9.0);
                if (floe < -0.42) continue;
                double ridge = Math.abs(ridges.getValue(x / 48.0, z / 48.0));
                any = true;
                if (ridge < 0.05 && floe > -0.12) {
                    int h = 1 + (int) ((0.05 - ridge) / 0.05 * 3.5) + random.nextInt(2);
                    level.setBlock(p, packed, 2);
                    level.setBlock(p.below(), packed, 2);
                    for (int i = 1; i <= h; i++) {
                        p.setY(y + i);
                        level.setBlock(p, i == h && random.nextInt(3) == 0 ? snow : random.nextInt(6) == 0 ? blue : packed, 2);
                    }
                } else if (floe > 0.16) {
                    level.setBlock(p, detail.getValue(x / 13.0 + 40, z / 13.0) > 0.15 ? snow : packed, 2);
                    level.setBlock(p.below(), packed, 2);
                } else {
                    level.setBlock(p, thin, 2);
                }
            }
        }
        return any;
    }
}
