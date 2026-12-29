package dev.frostbound.escalation.underfrost;

import com.google.common.collect.ImmutableSet;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.underfrost.block.CryoGeyserBlock;
import dev.frostbound.escalation.underfrost.block.CryoGeyserBlockEntity;
import dev.frostbound.escalation.underfrost.block.FrozenBlazeBlock;
import dev.frostbound.escalation.underfrost.block.IcicleBlock;
import dev.frostbound.escalation.underfrost.block.NitrogenBlock;
import dev.frostbound.escalation.underfrost.block.ThinIceBlock;
import dev.frostbound.escalation.underfrost.portal.UnderfrostPortalBlock;
import net.minecraft.core.registries.Registries;
import net.minecraft.util.valueproviders.UniformInt;
import net.minecraft.world.entity.ai.village.poi.PoiType;
import net.minecraft.world.level.block.AmethystClusterBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DropExperienceBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.properties.NoteBlockInstrument;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Underfrost blocks. Most of them are drawn on top of vanilla textures (see the models written by
 * tools/underfrost_datagen.py: a tinted vanilla base plus our overlay), so they sit naturally next to vanilla blocks.
 */
public final class UnderfrostBlocks {
    public static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(FrostEscalation.MODID);
    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, FrostEscalation.MODID);
    public static final DeferredRegister<PoiType> POI_TYPES = DeferredRegister.create(Registries.POINT_OF_INTEREST_TYPE, FrostEscalation.MODID);

    /** The ground of the Underfrost, in place of netherrack: frozen soil and stone. */
    public static final DeferredBlock<Block> PERMAFROST = BLOCKS.registerSimpleBlock("permafrost",
            BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_LIGHT_GRAY).instrument(NoteBlockInstrument.BASEDRUM)
                    .requiresCorrectToolForDrops().strength(1.0f, 4.0f).sound(SoundType.TUFF));
    /** Deep stone: the bottom layers and the floor of the nitrogen sea. */
    public static final DeferredBlock<Block> FROST_SLATE = BLOCKS.registerSimpleBlock("frost_slate",
            BlockBehaviour.Properties.of().mapColor(MapColor.DEEPSLATE).instrument(NoteBlockInstrument.BASEDRUM)
                    .requiresCorrectToolForDrops().strength(3.0f, 6.0f).sound(SoundType.DEEPSLATE));
    /** Nether quartz, frozen: drops vanilla quartz so AE2, Create and redstone recipes work unchanged. */
    public static final DeferredBlock<DropExperienceBlock> CRYO_QUARTZ_ORE = BLOCKS.registerBlock("cryo_quartz_ore",
            p -> new DropExperienceBlock(UniformInt.of(2, 5), p),
            BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_LIGHT_GRAY).instrument(NoteBlockInstrument.BASEDRUM)
                    .requiresCorrectToolForDrops().strength(2.0f, 4.0f).sound(SoundType.TUFF));
    /** Ancient debris of the cold: rare, buried, blast proof; smelts into netherite scrap. */
    public static final DeferredBlock<Block> RELIC_ICE = BLOCKS.registerSimpleBlock("relic_ice",
            BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_BLUE).requiresCorrectToolForDrops()
                    .strength(30.0f, 1200.0f).sound(SoundType.ANCIENT_DEBRIS));
    /** Glowstone of the cold: drops glowstone dust. */
    public static final DeferredBlock<Block> FROSTLIGHT = BLOCKS.registerSimpleBlock("frostlight",
            BlockBehaviour.Properties.of().mapColor(MapColor.ICE).strength(0.3f).sound(SoundType.GLASS)
                    .lightLevel(s -> 15));
    public static final DeferredBlock<Block> FROST_CRYSTAL = BLOCKS.registerSimpleBlock("frost_crystal",
            BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_LIGHT_BLUE).requiresCorrectToolForDrops()
                    .strength(1.5f).sound(SoundType.AMETHYST).lightLevel(s -> 7));
    public static final DeferredBlock<AmethystClusterBlock> FROST_CRYSTAL_CLUSTER = BLOCKS.registerBlock("frost_crystal_cluster",
            p -> new AmethystClusterBlock(7.0f, 3.0f, p),
            BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_LIGHT_BLUE).forceSolidOn().noOcclusion()
                    .sound(SoundType.AMETHYST_CLUSTER).strength(1.5f).lightLevel(s -> 5).pushReaction(PushReaction.DESTROY));
    /** A blaze asleep in old ice: break it and an angry blaze comes out (blaze rods, Create blaze burners). */
    public static final DeferredBlock<FrozenBlazeBlock> FROZEN_BLAZE = BLOCKS.registerBlock("frozen_blaze", FrozenBlazeBlock::new,
            BlockBehaviour.Properties.of().mapColor(MapColor.ICE).strength(1.2f).friction(0.98f).sound(SoundType.GLASS)
                    .lightLevel(s -> 9));
    /** Portal frame. Crafted from a Frost Core, obsidian and packed ice; as tough as obsidian. */
    public static final DeferredBlock<Block> CRYO_FRAME = BLOCKS.registerSimpleBlock("cryo_frame",
            BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_BLACK).instrument(NoteBlockInstrument.BASEDRUM)
                    .requiresCorrectToolForDrops().strength(50.0f, 1200.0f).lightLevel(s -> 4));
    public static final DeferredBlock<UnderfrostPortalBlock> UNDERFROST_PORTAL = BLOCKS.registerBlock("underfrost_portal",
            UnderfrostPortalBlock::new,
            BlockBehaviour.Properties.of().noCollission().strength(-1.0f).sound(SoundType.GLASS).lightLevel(s -> 11)
                    .pushReaction(PushReaction.BLOCK).noLootTable());
    public static final DeferredBlock<CryoGeyserBlock> CRYO_GEYSER = BLOCKS.registerBlock("cryo_geyser", CryoGeyserBlock::new,
            BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_LIGHT_GRAY).instrument(NoteBlockInstrument.BASEDRUM)
                    .requiresCorrectToolForDrops().strength(2.0f, 6.0f).sound(SoundType.TUFF)
                    .lightLevel(s -> s.getValue(CryoGeyserBlock.PHASE) == CryoGeyserBlock.Phase.ERUPTING ? 12 : 5));
    public static final DeferredBlock<NitrogenBlock> LIQUID_NITROGEN = BLOCKS.registerBlock("liquid_nitrogen",
            p -> new NitrogenBlock(UnderfrostFluids.SOURCE.get(), p),
            BlockBehaviour.Properties.of().mapColor(MapColor.ICE).replaceable().noCollission().strength(100.0f)
                    .pushReaction(PushReaction.DESTROY).noLootTable().liquid().sound(SoundType.EMPTY).lightLevel(s -> 10));

    /** Hangs under ceilings and overhangs; falls on whoever walks below (hazard, see IcicleBlock). */
    public static final DeferredBlock<IcicleBlock> ICICLE = BLOCKS.registerBlock("icicle", IcicleBlock::new,
            BlockBehaviour.Properties.of().mapColor(MapColor.ICE).noOcclusion().strength(0.4f).sound(SoundType.GLASS)
                    .pushReaction(PushReaction.DESTROY).isRedstoneConductor((s, l, p) -> false));
    /** Thin ice over the nitrogen of the hummocks; cracks under weight (hazard, see ThinIceBlock). */
    public static final DeferredBlock<ThinIceBlock> THIN_ICE = BLOCKS.registerBlock("thin_ice", ThinIceBlock::new,
            BlockBehaviour.Properties.ofFullCopy(Blocks.ICE).strength(0.3f).lightLevel(s -> 0));

    @SuppressWarnings("DataFlowIssue")
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<CryoGeyserBlockEntity>> GEYSER_ENTITY =
            BLOCK_ENTITIES.register("cryo_geyser", () -> BlockEntityType.Builder.of(CryoGeyserBlockEntity::new, CRYO_GEYSER.get()).build(null));

    /** Lets the portal forcer find existing Underfrost portals the way vanilla finds nether portals. */
    public static final DeferredHolder<PoiType, PoiType> PORTAL_POI = POI_TYPES.register("underfrost_portal",
            () -> new PoiType(ImmutableSet.copyOf(UNDERFROST_PORTAL.get().getStateDefinition().getPossibleStates()), 0, 1));

    private UnderfrostBlocks() {}
}
