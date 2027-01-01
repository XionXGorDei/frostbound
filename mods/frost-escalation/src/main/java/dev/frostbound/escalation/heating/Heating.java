package dev.frostbound.escalation.heating;

import java.util.function.Function;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.net.MachineGhostsPayload;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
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
 * The heating network: furnace II (the boiler house), furnace III (the thaw reactor), heat pipes, radiators and the
 * cryo condenser. Furnace I (the settlement furnace, package furnace) heats the room around it; II and III heat rooms
 * only through radiators on a heat main the player lays. Design and numbers: docs/heating.md.
 */
public final class Heating {
    public static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(FrostEscalation.MODID);
    public static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(FrostEscalation.MODID);
    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, FrostEscalation.MODID);
    public static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(Registries.MENU, FrostEscalation.MODID);

    private static BlockBehaviour.Properties metal(MapColor colour) {
        return BlockBehaviour.Properties.of().mapColor(colour).strength(3.5f, 6f).sound(SoundType.METAL).requiresCorrectToolForDrops();
    }

    private static BlockBehaviour.Properties part(MapColor colour) {
        return metal(colour).noOcclusion().pushReaction(PushReaction.BLOCK).isViewBlocking((s, l, p) -> false)
                .isSuffocating((s, l, p) -> false);
    }

    // furnace II: the boiler house
    public static final DeferredBlock<BoilerHeartBlock> BOILER_HEART = BLOCKS.registerBlock("boiler_heart", BoilerHeartBlock::new,
            metal(MapColor.COLOR_GRAY).noOcclusion().pushReaction(PushReaction.BLOCK).lightLevel(s -> s.getValue(MachineHeartBlock.LIT) ? 13 : 0));
    /** Riveted boiler steel: the drum. */
    public static final DeferredBlock<Block> BOILER_PLATE = BLOCKS.registerSimpleBlock("boiler_plate", metal(MapColor.COLOR_GRAY));
    /** A flange the heat main starts from: the ends of the boiler drum, the back of the reactor. */
    public static final DeferredBlock<HeatOutletBlock> HEAT_OUTLET = BLOCKS.registerBlock("heat_outlet", HeatOutletBlock::new,
            metal(MapColor.COLOR_ORANGE));
    public static final DeferredBlock<BoilerPartBlock> BOILER_PART = BLOCKS.registerBlock("boiler_part", BoilerPartBlock::new,
            part(MapColor.COLOR_GRAY));

    // furnace III: the thaw reactor
    public static final DeferredBlock<ReactorControllerBlock> REACTOR_CONTROLLER = BLOCKS.registerBlock("reactor_controller",
            ReactorControllerBlock::new, metal(MapColor.COLOR_LIGHT_BLUE).noOcclusion().pushReaction(PushReaction.BLOCK)
                    .lightLevel(s -> s.getValue(MachineHeartBlock.LIT) ? 10 : 0));
    /** The core with the frost core inside: the heart of the tower. */
    public static final DeferredBlock<Block> REACTOR_CORE = BLOCKS.registerSimpleBlock("reactor_core",
            metal(MapColor.COLOR_ORANGE).lightLevel(s -> 6));
    public static final DeferredBlock<Block> REACTOR_PLATE = BLOCKS.registerSimpleBlock("reactor_plate", metal(MapColor.DEEPSLATE));
    public static final DeferredBlock<Block> REACTOR_CASING = BLOCKS.registerSimpleBlock("reactor_casing", metal(MapColor.COLOR_LIGHT_BLUE));
    public static final DeferredBlock<Block> CRYO_GLASS = BLOCKS.registerBlock("cryo_glass", p -> new net.minecraft.world.level.block.TransparentBlock(p),
            BlockBehaviour.Properties.of().mapColor(MapColor.ICE).strength(1.5f, 6f).sound(SoundType.GLASS).noOcclusion()
                    .isValidSpawn((s, l, p, e) -> false).isRedstoneConductor((s, l, p) -> false).isSuffocating((s, l, p) -> false)
                    .isViewBlocking((s, l, p) -> false));
    public static final DeferredBlock<Block> COIL = BLOCKS.registerSimpleBlock("superconducting_coil", metal(MapColor.COLOR_ORANGE));
    public static final DeferredBlock<Block> ENERGY_PORT = BLOCKS.registerSimpleBlock("reactor_energy_port", metal(MapColor.COLOR_RED));
    public static final DeferredBlock<Block> NITROGEN_PORT = BLOCKS.registerSimpleBlock("reactor_nitrogen_port", metal(MapColor.COLOR_CYAN));
    public static final DeferredBlock<ReactorPartBlock> REACTOR_PART = BLOCKS.registerBlock("reactor_part", ReactorPartBlock::new,
            part(MapColor.COLOR_LIGHT_BLUE));

    // the network
    public static final DeferredBlock<HeatPipeBlock> HEAT_PIPE = BLOCKS.registerBlock("heat_pipe", p -> new HeatPipeBlock(p, false),
            BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_ORANGE).strength(1.5f, 6f).sound(SoundType.COPPER).noOcclusion());
    public static final DeferredBlock<HeatPipeBlock> INSULATED_HEAT_PIPE = BLOCKS.registerBlock("insulated_heat_pipe",
            p -> new HeatPipeBlock(p, true),
            BlockBehaviour.Properties.of().mapColor(MapColor.WOOL).strength(1.5f, 6f).sound(SoundType.WOOL).noOcclusion());
    public static final DeferredBlock<RadiatorBlock> RADIATOR = BLOCKS.registerBlock("radiator", RadiatorBlock::new,
            BlockBehaviour.Properties.of().mapColor(MapColor.METAL).strength(2.5f, 6f).sound(SoundType.METAL).noOcclusion()
                    .requiresCorrectToolForDrops());
    public static final DeferredBlock<CryoCondenserBlock> CRYO_CONDENSER = BLOCKS.registerBlock("cryo_condenser",
            CryoCondenserBlock::new, metal(MapColor.COLOR_LIGHT_BLUE).noOcclusion());

    public static final DeferredItem<BlockItem> BOILER_HEART_ITEM = ITEMS.registerItem("boiler_heart",
            p -> new MachineHeartItem(BOILER_HEART.get(), p), new Item.Properties().rarity(Rarity.UNCOMMON));
    public static final DeferredItem<BlockItem> REACTOR_CONTROLLER_ITEM = ITEMS.registerItem("reactor_controller",
            p -> new MachineHeartItem(REACTOR_CONTROLLER.get(), p), new Item.Properties().rarity(Rarity.RARE));
    public static final DeferredItem<BlockItem> BOILER_PLATE_ITEM = ITEMS.registerSimpleBlockItem(BOILER_PLATE);
    public static final DeferredItem<BlockItem> HEAT_OUTLET_ITEM = ITEMS.registerSimpleBlockItem(HEAT_OUTLET);
    public static final DeferredItem<BlockItem> REACTOR_CORE_ITEM = ITEMS.registerItem("reactor_core",
            p -> new BlockItem(REACTOR_CORE.get(), p), new Item.Properties().rarity(Rarity.RARE));
    public static final DeferredItem<BlockItem> REACTOR_PLATE_ITEM = ITEMS.registerSimpleBlockItem(REACTOR_PLATE);
    public static final DeferredItem<BlockItem> REACTOR_CASING_ITEM = ITEMS.registerSimpleBlockItem(REACTOR_CASING);
    public static final DeferredItem<BlockItem> CRYO_GLASS_ITEM = ITEMS.registerSimpleBlockItem(CRYO_GLASS);
    public static final DeferredItem<BlockItem> COIL_ITEM = ITEMS.registerSimpleBlockItem(COIL);
    public static final DeferredItem<BlockItem> ENERGY_PORT_ITEM = ITEMS.registerSimpleBlockItem(ENERGY_PORT);
    public static final DeferredItem<BlockItem> NITROGEN_PORT_ITEM = ITEMS.registerSimpleBlockItem(NITROGEN_PORT);
    public static final DeferredItem<BlockItem> HEAT_PIPE_ITEM = ITEMS.registerSimpleBlockItem(HEAT_PIPE);
    public static final DeferredItem<BlockItem> INSULATED_HEAT_PIPE_ITEM = ITEMS.registerSimpleBlockItem(INSULATED_HEAT_PIPE);
    public static final DeferredItem<BlockItem> RADIATOR_ITEM = ITEMS.registerSimpleBlockItem(RADIATOR);
    public static final DeferredItem<BlockItem> CRYO_CONDENSER_ITEM = ITEMS.registerSimpleBlockItem(CRYO_CONDENSER);

    @SuppressWarnings("DataFlowIssue")
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<BoilerBlockEntity>> BOILER_BE = BLOCK_ENTITIES.register("boiler",
            () -> BlockEntityType.Builder.of(BoilerBlockEntity::new, BOILER_HEART.get()).build(null));
    @SuppressWarnings("DataFlowIssue")
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<ReactorBlockEntity>> REACTOR_BE = BLOCK_ENTITIES.register("reactor",
            () -> BlockEntityType.Builder.of(ReactorBlockEntity::new, REACTOR_CONTROLLER.get()).build(null));
    @SuppressWarnings("DataFlowIssue")
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<RadiatorBlockEntity>> RADIATOR_BE = BLOCK_ENTITIES.register("radiator",
            () -> BlockEntityType.Builder.of(RadiatorBlockEntity::new, RADIATOR.get()).build(null));
    @SuppressWarnings("DataFlowIssue")
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<CryoCondenserBlockEntity>> CONDENSER_BE =
            BLOCK_ENTITIES.register("cryo_condenser", () -> BlockEntityType.Builder.of(CryoCondenserBlockEntity::new, CRYO_CONDENSER.get()).build(null));

    public static final DeferredHolder<MenuType<?>, MenuType<BoilerMenu>> BOILER_MENU =
            MENUS.register("boiler", () -> IMenuTypeExtension.create(BoilerMenu::new));
    public static final DeferredHolder<MenuType<?>, MenuType<ReactorMenu>> REACTOR_MENU =
            MENUS.register("reactor", () -> IMenuTypeExtension.create(ReactorMenu::new));

    public static final Multiblock<BoilerKind> BOILER_PATTERN = new Multiblock<>(BoilerKind.pattern(), new BlockPos(0, 1, 1),
            BOILER_HEART, BOILER_PART, BoilerPartBlock.KIND);
    public static final Multiblock<ReactorKind> REACTOR_PATTERN = new Multiblock<>(ReactorKind.pattern(), new BlockPos(0, 3, 2),
            REACTOR_CONTROLLER, REACTOR_PART, ReactorPartBlock.KIND);

    private Heating() {}

    public static void register(IEventBus modBus, ModContainer container) {
        container.registerConfig(ModConfig.Type.SERVER, HeatingConfig.SPEC, "frostescalation-heating-server.toml");
        BLOCKS.register(modBus);
        ITEMS.register(modBus);
        BLOCK_ENTITIES.register(modBus);
        MENUS.register(modBus);
        MultiblockGuide.add(BOILER_PATTERN, BOILER_HEART, "boiler", 2);
        MultiblockGuide.add(REACTOR_PATTERN, REACTOR_CONTROLLER, "reactor", 3);
        modBus.addListener(Heating::addToTabs);
        modBus.addListener(Heating::capabilities);
        modBus.addListener(Heating::payloads);
        NeoForge.EVENT_BUS.addListener(HeatingCommands::register);
        NeoForge.EVENT_BUS.addListener(RadiatorBlockEntity::onLevelUnload);
    }

    private static void addToTabs(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey() != CreativeModeTabs.FUNCTIONAL_BLOCKS) return;
        for (DeferredItem<?> item : new DeferredItem<?>[] {BOILER_HEART_ITEM, BOILER_PLATE_ITEM, HEAT_OUTLET_ITEM, HEAT_PIPE_ITEM,
                INSULATED_HEAT_PIPE_ITEM, RADIATOR_ITEM, REACTOR_CONTROLLER_ITEM, REACTOR_CORE_ITEM, REACTOR_PLATE_ITEM, REACTOR_CASING_ITEM,
                CRYO_GLASS_ITEM, COIL_ITEM, ENERGY_PORT_ITEM, NITROGEN_PORT_ITEM, CRYO_CONDENSER_ITEM}) {
            event.accept(item);
        }
    }

    private static <T> T boilerAt(net.minecraft.world.level.Level level, BlockPos pos, Function<BoilerBlockEntity, T> f) {
        return BOILER_PART.get().sourceOf(level, pos) instanceof BoilerBlockEntity b ? f.apply(b) : null;
    }

    private static <T> T reactorAt(net.minecraft.world.level.Level level, BlockPos pos, Function<ReactorBlockEntity, T> f) {
        return REACTOR_PART.get().sourceOf(level, pos) instanceof ReactorBlockEntity r ? f.apply(r) : null;
    }

    /** Fuel goes in through the heart or the firebrick of the boiler; energy and nitrogen through the reactor's ports. */
    private static void capabilities(RegisterCapabilitiesEvent event) {
        event.registerBlockEntity(Capabilities.ItemHandler.BLOCK, BOILER_BE.get(), (be, side) -> be.fuelHandler());
        event.registerBlockEntity(Capabilities.FluidHandler.BLOCK, BOILER_BE.get(), (be, side) -> be.tank());
        event.registerBlock(Capabilities.ItemHandler.BLOCK, (level, pos, state, be, side) ->
                state.getValue(BoilerPartBlock.KIND) == BoilerKind.FIREBRICK ? boilerAt(level, pos, BoilerBlockEntity::fuelHandler) : null,
                BOILER_PART.get());
        event.registerBlock(Capabilities.FluidHandler.BLOCK, (level, pos, state, be, side) ->
                state.getValue(BoilerPartBlock.KIND) == BoilerKind.FIREBRICK ? boilerAt(level, pos, BoilerBlockEntity::tank) : null,
                BOILER_PART.get());
        event.registerBlock(Capabilities.EnergyStorage.BLOCK, (level, pos, state, be, side) ->
                state.getValue(ReactorPartBlock.KIND) == ReactorKind.ENERGY ? reactorAt(level, pos, ReactorBlockEntity::energy) : null,
                REACTOR_PART.get());
        event.registerBlock(Capabilities.FluidHandler.BLOCK, (level, pos, state, be, side) ->
                state.getValue(ReactorPartBlock.KIND) == ReactorKind.NITROGEN ? reactorAt(level, pos, ReactorBlockEntity::nitrogen) : null,
                REACTOR_PART.get());
        event.registerBlockEntity(Capabilities.EnergyStorage.BLOCK, CONDENSER_BE.get(), (be, side) -> be.energy());
        event.registerBlockEntity(Capabilities.FluidHandler.BLOCK, CONDENSER_BE.get(), (be, side) -> be.tank());
    }

    private static void payloads(RegisterPayloadHandlersEvent event) {
        event.registrar("1").playToClient(MachineGhostsPayload.TYPE, MachineGhostsPayload.CODEC,
                (payload, ctx) -> ctx.enqueueWork(() -> dev.frostbound.escalation.client.furnace.GhostBlocks.show(payload)));
    }
}
