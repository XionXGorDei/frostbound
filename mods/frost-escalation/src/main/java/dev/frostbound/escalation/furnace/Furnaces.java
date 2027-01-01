package dev.frostbound.escalation.furnace;

import com.mojang.serialization.Codec;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.heating.MultiblockGuide;
import dev.frostbound.escalation.net.FurnaceGhostsPayload;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.ModList;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.extensions.IMenuTypeExtension;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * The settlement furnace (печь поселения): a 3x3x5 multiblock built from the blocks below around a heart. Once formed
 * it is one machine drawn by its block entity renderer, and it heats the closed room around it (see HeatRoom).
 * Design and numbers: docs/settlement-furnace.md.
 */
public final class Furnaces {
    public static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(FrostEscalation.MODID);
    public static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(FrostEscalation.MODID);
    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, FrostEscalation.MODID);
    public static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(Registries.MENU, FrostEscalation.MODID);
    public static final DeferredRegister.DataComponents COMPONENTS =
            DeferredRegister.createDataComponents(Registries.DATA_COMPONENT_TYPE, FrostEscalation.MODID);

    public static final DeferredBlock<FurnaceHeartBlock> HEART = BLOCKS.registerBlock("furnace_heart", FurnaceHeartBlock::new,
            BlockBehaviour.Properties.of().mapColor(MapColor.TERRACOTTA_ORANGE).strength(3.5f, 6f).sound(SoundType.COPPER)
                    .requiresCorrectToolForDrops().noOcclusion().pushReaction(PushReaction.BLOCK)
                    .lightLevel(s -> s.getValue(FurnaceHeartBlock.LIT) ? 13 : 0));
    /** Refractory brick masonry: the ash pit and the core of the firebox. */
    public static final DeferredBlock<Block> FIREBRICK = BLOCKS.registerSimpleBlock("furnace_firebrick",
            BlockBehaviour.Properties.of().mapColor(MapColor.SAND).strength(2.5f, 6f).sound(SoundType.STONE)
                    .requiresCorrectToolForDrops());
    /** Riveted copper boiler plate in a steel frame: the shell. */
    public static final DeferredBlock<Block> CASING = BLOCKS.registerSimpleBlock("furnace_casing",
            BlockBehaviour.Properties.of().mapColor(MapColor.TERRACOTTA_ORANGE).strength(3f, 6f).sound(SoundType.COPPER)
                    .requiresCorrectToolForDrops());
    /** Cast-iron grate of the firebox. */
    public static final DeferredBlock<Block> GRATE = BLOCKS.registerSimpleBlock("furnace_grate",
            BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_GRAY).strength(3f, 6f).sound(SoundType.METAL)
                    .requiresCorrectToolForDrops().noOcclusion());
    /** Iron flue pipe: two on top of the furnace, more to lead the smoke through a roof. */
    public static final DeferredBlock<FlueBlock> FLUE = BLOCKS.registerBlock("furnace_flue", FlueBlock::new,
            BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_BLACK).strength(2.5f, 6f).sound(SoundType.METAL)
                    .requiresCorrectToolForDrops().noOcclusion());
    /** What the parts become once the furnace is formed: invisible, the renderer of the heart draws the machine. */
    public static final DeferredBlock<FurnacePartBlock> PART = BLOCKS.registerBlock("furnace_part", FurnacePartBlock::new,
            BlockBehaviour.Properties.of().mapColor(MapColor.TERRACOTTA_ORANGE).strength(3f, 6f).sound(SoundType.COPPER)
                    .requiresCorrectToolForDrops().noOcclusion().pushReaction(PushReaction.BLOCK)
                    .isViewBlocking((s, l, p) -> false).isSuffocating((s, l, p) -> false));

    public static final DeferredHolder<DataComponentType<?>, DataComponentType<Integer>> TIER =
            COMPONENTS.registerComponentType("furnace_tier", b -> b.persistent(Codec.intRange(1, 3)).networkSynchronized(ByteBufCodecs.VAR_INT));

    public static final DeferredItem<BlockItem> HEART_ITEM = ITEMS.registerItem("furnace_heart",
            p -> new FurnaceHeartItem(HEART.get(), p), new Item.Properties().rarity(Rarity.UNCOMMON));
    public static final DeferredItem<BlockItem> FIREBRICK_ITEM = ITEMS.registerSimpleBlockItem(FIREBRICK);
    public static final DeferredItem<BlockItem> CASING_ITEM = ITEMS.registerSimpleBlockItem(CASING);
    public static final DeferredItem<BlockItem> GRATE_ITEM = ITEMS.registerSimpleBlockItem(GRATE);
    public static final DeferredItem<BlockItem> FLUE_ITEM = ITEMS.registerSimpleBlockItem(FLUE);

    @SuppressWarnings("DataFlowIssue")
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<SettlementFurnaceBlockEntity>> FURNACE =
            BLOCK_ENTITIES.register("settlement_furnace",
                    () -> BlockEntityType.Builder.of(SettlementFurnaceBlockEntity::new, HEART.get()).build(null));
    public static final DeferredHolder<MenuType<?>, MenuType<SettlementFurnaceMenu>> MENU =
            MENUS.register("settlement_furnace", () -> IMenuTypeExtension.create(SettlementFurnaceMenu::new));

    private Furnaces() {}

    public static void register(IEventBus modBus, ModContainer container) {
        container.registerConfig(ModConfig.Type.SERVER, FurnaceConfig.SPEC, "frostescalation-furnace-server.toml");
        BLOCKS.register(modBus);
        ITEMS.register(modBus);
        BLOCK_ENTITIES.register(modBus);
        MENUS.register(modBus);
        COMPONENTS.register(modBus);
        MultiblockGuide.add(FurnacePattern.ENTRIES, FurnacePattern.Entry::local, e -> e.kind().block(), HEART, "settlement_furnace", 1);
        modBus.addListener(Furnaces::addToTabs);
        modBus.addListener(Furnaces::capabilities);
        modBus.addListener(Furnaces::payloads);
        NeoForge.EVENT_BUS.addListener(FurnaceCommands::register);
        NeoForge.EVENT_BUS.addListener(FurnaceRooms::onLevelUnload);
        if (ModList.get().isLoaded("cold_sweat")) {
            dev.frostbound.escalation.furnace.compat.ColdSweatCompat.init();
        }
    }

    private static void addToTabs(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey() == CreativeModeTabs.FUNCTIONAL_BLOCKS) {
            event.accept(HEART_ITEM);
            event.accept(FIREBRICK_ITEM);
            event.accept(CASING_ITEM);
            event.accept(GRATE_ITEM);
            event.accept(FLUE_ITEM);
        }
    }

    /** Hoppers and pipes put fuel in through the heart or any grate of the formed furnace. */
    private static void capabilities(RegisterCapabilitiesEvent event) {
        event.registerBlockEntity(Capabilities.ItemHandler.BLOCK, FURNACE.get(), (be, side) -> be.fuelHandler());
        event.registerBlock(Capabilities.ItemHandler.BLOCK, (level, pos, state, be, side) -> {
            if (state.getValue(FurnacePartBlock.KIND) != PartKind.GRATE) return null;
            SettlementFurnaceBlockEntity furnace = FurnacePattern.heartOf(level, pos);
            return furnace == null ? null : furnace.fuelHandler();
        }, PART.get());
    }

    private static void payloads(RegisterPayloadHandlersEvent event) {
        event.registrar("1").playToClient(FurnaceGhostsPayload.TYPE, FurnaceGhostsPayload.CODEC,
                (payload, ctx) -> ctx.enqueueWork(() -> dev.frostbound.escalation.client.furnace.GhostBlocks.show(payload)));
    }
}
