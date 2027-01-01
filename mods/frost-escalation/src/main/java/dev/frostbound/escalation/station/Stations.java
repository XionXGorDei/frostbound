package dev.frostbound.escalation.station;

import java.util.function.Function;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;

import dev.frostbound.escalation.FrostEscalation;
import dev.frostbound.escalation.heating.MachineHeartBlock;
import dev.frostbound.escalation.heating.MachineHeartItem;
import dev.frostbound.escalation.heating.Multiblock;
import dev.frostbound.escalation.heating.MultiblockGuide;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.coordinates.BlockPosArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.extensions.IMenuTypeExtension;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Station machines for the everyday chores of a base in the eternal winter: the snow melter (water), the weather
 * station (forecast), the radio mast (ruins, caravans, warnings) and the base control panel (everything at a glance).
 * All are multiblocks on heating.Multiblock. Design and numbers: docs/stations.md.
 */
public final class Stations {
    public static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(FrostEscalation.MODID);
    public static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(FrostEscalation.MODID);
    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, FrostEscalation.MODID);
    public static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(Registries.MENU, FrostEscalation.MODID);

    private static BlockBehaviour.Properties metal(MapColor colour) {
        return BlockBehaviour.Properties.of().mapColor(colour).strength(3f, 6f).sound(SoundType.METAL).requiresCorrectToolForDrops();
    }

    private static BlockBehaviour.Properties part(MapColor colour) {
        return metal(colour).noOcclusion().pushReaction(PushReaction.BLOCK).isViewBlocking((s, l, p) -> false)
                .isSuffocating((s, l, p) -> false);
    }

    // the snow melter
    public static final DeferredBlock<SnowMelterHeartBlock> MELTER_HEART = BLOCKS.registerBlock("snow_melter", SnowMelterHeartBlock::new,
            BlockBehaviour.Properties.of().mapColor(MapColor.TERRACOTTA_ORANGE).strength(3f, 6f).sound(SoundType.STONE)
                    .requiresCorrectToolForDrops().noOcclusion().pushReaction(PushReaction.BLOCK)
                    .lightLevel(s -> s.getValue(MachineHeartBlock.LIT) ? 12 : 0));
    /** Riveted copper sheet of the vat. */
    public static final DeferredBlock<Block> MELTER_TANK = BLOCKS.registerBlock("melter_tank", Block::new,
            BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_ORANGE).strength(3f, 6f).sound(SoundType.COPPER).requiresCorrectToolForDrops());
    /** The iron bowl with a grate that catches snow. */
    public static final DeferredBlock<Block> MELTER_HOPPER = BLOCKS.registerBlock("melter_hopper", Block::new,
            metal(MapColor.METAL).noOcclusion());
    public static final DeferredBlock<SnowMelterPartBlock> MELTER_PART = BLOCKS.registerBlock("melter_part", SnowMelterPartBlock::new,
            part(MapColor.COLOR_ORANGE));

    // the weather station
    public static final VoxelShape MAST_SHAPE = Block.box(5, 0, 5, 11, 16, 11), ANEMOMETER_SHAPE = Block.box(3, 0, 3, 13, 14, 13),
            SHELTER_SHAPE = Block.box(1, 0, 1, 15, 15, 15), GAUGE_SHAPE = Block.box(4, 0, 4, 12, 15, 12);
    public static final DeferredBlock<WeatherStationHeartBlock> WEATHER_HEART = BLOCKS.registerBlock("weather_station",
            WeatherStationHeartBlock::new, metal(MapColor.TERRACOTTA_WHITE).noOcclusion().pushReaction(PushReaction.BLOCK));
    public static final DeferredBlock<ShapedBlock> WEATHER_MAST = BLOCKS.registerBlock("weather_mast", p -> new ShapedBlock(p, MAST_SHAPE),
            metal(MapColor.METAL).noOcclusion());
    public static final DeferredBlock<ShapedBlock> ANEMOMETER = BLOCKS.registerBlock("anemometer", p -> new ShapedBlock(p, ANEMOMETER_SHAPE),
            metal(MapColor.METAL).noOcclusion());
    public static final DeferredBlock<ShapedBlock> INSTRUMENT_SHELTER = BLOCKS.registerBlock("instrument_shelter",
            p -> new ShapedBlock(p, SHELTER_SHAPE), BlockBehaviour.Properties.of().mapColor(MapColor.SNOW).strength(2f, 3f)
                    .sound(SoundType.WOOD).noOcclusion());
    public static final DeferredBlock<ShapedBlock> SNOW_GAUGE = BLOCKS.registerBlock("snow_gauge", p -> new ShapedBlock(p, GAUGE_SHAPE),
            metal(MapColor.METAL).noOcclusion());
    public static final DeferredBlock<WeatherStationPartBlock> WEATHER_PART = BLOCKS.registerBlock("weather_part",
            WeatherStationPartBlock::new, part(MapColor.METAL));

    // the radio mast
    public static final VoxelShape ANTENNA_SHAPE = Block.box(5, 0, 5, 11, 16, 11), ANCHOR_SHAPE = Block.box(3, 0, 3, 13, 8, 13);
    public static final DeferredBlock<RadioHeartBlock> RADIO_HEART = BLOCKS.registerBlock("radio_station", RadioHeartBlock::new,
            metal(MapColor.COLOR_GREEN).noOcclusion().pushReaction(PushReaction.BLOCK));
    public static final DeferredBlock<Block> MAST_FOOTING = BLOCKS.registerSimpleBlock("mast_footing",
            BlockBehaviour.Properties.of().mapColor(MapColor.STONE).strength(3f, 9f).sound(SoundType.STONE).requiresCorrectToolForDrops());
    public static final DeferredBlock<MastSectionBlock> MAST_SECTION = BLOCKS.registerBlock("mast_section", MastSectionBlock::new,
            metal(MapColor.COLOR_RED).noOcclusion());
    public static final DeferredBlock<ShapedBlock> MAST_ANTENNA = BLOCKS.registerBlock("mast_antenna", p -> new ShapedBlock(p, ANTENNA_SHAPE),
            metal(MapColor.COLOR_RED).noOcclusion().lightLevel(s -> 9));
    public static final DeferredBlock<ShapedBlock> GUY_ANCHOR = BLOCKS.registerBlock("guy_anchor", p -> new ShapedBlock(p, ANCHOR_SHAPE),
            BlockBehaviour.Properties.of().mapColor(MapColor.STONE).strength(3f, 9f).sound(SoundType.STONE).requiresCorrectToolForDrops()
                    .noOcclusion());
    public static final DeferredBlock<RadioPartBlock> RADIO_PART = BLOCKS.registerBlock("radio_part", RadioPartBlock::new,
            part(MapColor.STONE));

    // the base control panel
    public static final DeferredBlock<ControlPanelHeartBlock> PANEL_HEART = BLOCKS.registerBlock("control_panel", ControlPanelHeartBlock::new,
            metal(MapColor.COLOR_GRAY).noOcclusion().pushReaction(PushReaction.BLOCK).lightLevel(s -> s.getValue(MachineHeartBlock.LIT) ? 7 : 0));
    public static final DeferredBlock<Block> PANEL_DESK = BLOCKS.registerSimpleBlock("panel_desk", metal(MapColor.COLOR_GRAY).noOcclusion());
    public static final DeferredBlock<Block> PANEL_SCREEN = BLOCKS.registerSimpleBlock("panel_screen", metal(MapColor.COLOR_BLACK).noOcclusion());
    public static final DeferredBlock<ControlPanelPartBlock> PANEL_PART = BLOCKS.registerBlock("panel_part", ControlPanelPartBlock::new,
            part(MapColor.COLOR_GRAY));

    public static final DeferredItem<BlockItem> MELTER_HEART_ITEM = ITEMS.registerItem("snow_melter",
            p -> new MachineHeartItem(MELTER_HEART.get(), p), new Item.Properties().rarity(Rarity.UNCOMMON));
    public static final DeferredItem<BlockItem> MELTER_TANK_ITEM = ITEMS.registerSimpleBlockItem(MELTER_TANK);
    public static final DeferredItem<BlockItem> MELTER_HOPPER_ITEM = ITEMS.registerSimpleBlockItem(MELTER_HOPPER);
    public static final DeferredItem<BlockItem> WEATHER_HEART_ITEM = ITEMS.registerItem("weather_station",
            p -> new MachineHeartItem(WEATHER_HEART.get(), p), new Item.Properties().rarity(Rarity.UNCOMMON));
    public static final DeferredItem<BlockItem> WEATHER_MAST_ITEM = ITEMS.registerSimpleBlockItem(WEATHER_MAST);
    public static final DeferredItem<BlockItem> ANEMOMETER_ITEM = ITEMS.registerSimpleBlockItem(ANEMOMETER);
    public static final DeferredItem<BlockItem> INSTRUMENT_SHELTER_ITEM = ITEMS.registerSimpleBlockItem(INSTRUMENT_SHELTER);
    public static final DeferredItem<BlockItem> SNOW_GAUGE_ITEM = ITEMS.registerSimpleBlockItem(SNOW_GAUGE);
    public static final DeferredItem<BlockItem> RADIO_HEART_ITEM = ITEMS.registerItem("radio_station",
            p -> new MachineHeartItem(RADIO_HEART.get(), p), new Item.Properties().rarity(Rarity.UNCOMMON));
    public static final DeferredItem<BlockItem> MAST_FOOTING_ITEM = ITEMS.registerSimpleBlockItem(MAST_FOOTING);
    public static final DeferredItem<BlockItem> MAST_SECTION_ITEM = ITEMS.registerSimpleBlockItem(MAST_SECTION);
    public static final DeferredItem<BlockItem> MAST_ANTENNA_ITEM = ITEMS.registerSimpleBlockItem(MAST_ANTENNA);
    public static final DeferredItem<BlockItem> GUY_ANCHOR_ITEM = ITEMS.registerSimpleBlockItem(GUY_ANCHOR);
    public static final DeferredItem<BlockItem> PANEL_HEART_ITEM = ITEMS.registerItem("control_panel",
            p -> new MachineHeartItem(PANEL_HEART.get(), p), new Item.Properties().rarity(Rarity.RARE));
    public static final DeferredItem<BlockItem> PANEL_DESK_ITEM = ITEMS.registerSimpleBlockItem(PANEL_DESK);
    public static final DeferredItem<BlockItem> PANEL_SCREEN_ITEM = ITEMS.registerSimpleBlockItem(PANEL_SCREEN);

    @SuppressWarnings("DataFlowIssue")
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<SnowMelterBlockEntity>> MELTER_BE = BLOCK_ENTITIES.register(
            "snow_melter", () -> BlockEntityType.Builder.of(SnowMelterBlockEntity::new, MELTER_HEART.get()).build(null));

    @SuppressWarnings("DataFlowIssue")
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<WeatherStationBlockEntity>> WEATHER_BE = BLOCK_ENTITIES.register(
            "weather_station", () -> BlockEntityType.Builder.of(WeatherStationBlockEntity::new, WEATHER_HEART.get()).build(null));

    @SuppressWarnings("DataFlowIssue")
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<RadioBlockEntity>> RADIO_BE = BLOCK_ENTITIES.register(
            "radio_station", () -> BlockEntityType.Builder.of(RadioBlockEntity::new, RADIO_HEART.get()).build(null));
    @SuppressWarnings("DataFlowIssue")
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<ControlPanelBlockEntity>> PANEL_BE = BLOCK_ENTITIES.register(
            "control_panel", () -> BlockEntityType.Builder.of(ControlPanelBlockEntity::new, PANEL_HEART.get()).build(null));
    public static final DeferredHolder<MenuType<?>, MenuType<ControlMenu>> PANEL_MENU =
            MENUS.register("control_panel", () -> IMenuTypeExtension.create(ControlMenu::new));
    public static final DeferredHolder<MenuType<?>, MenuType<RadioMenu>> RADIO_MENU =
            MENUS.register("radio_station", () -> IMenuTypeExtension.create(RadioMenu::new));
    public static final DeferredHolder<MenuType<?>, MenuType<WeatherMenu>> WEATHER_MENU =
            MENUS.register("weather_station", () -> IMenuTypeExtension.create(WeatherMenu::new));
    public static final DeferredHolder<MenuType<?>, MenuType<SnowMelterMenu>> MELTER_MENU =
            MENUS.register("snow_melter", () -> IMenuTypeExtension.create(SnowMelterMenu::new));

    public static final Multiblock<MelterKind> MELTER_PATTERN = new Multiblock<>(MelterKind.pattern(), new BlockPos(0, 1, 1),
            MELTER_HEART, MELTER_PART, SnowMelterPartBlock.KIND);

    public static final Multiblock<WeatherKind> WEATHER_PATTERN = new Multiblock<>(WeatherKind.pattern(), new BlockPos(0, 2, 1),
            WEATHER_HEART, WEATHER_PART, WeatherStationPartBlock.KIND);

    public static final Multiblock<RadioKind> RADIO_PATTERN = new Multiblock<>(RadioKind.pattern(), new BlockPos(0, 3, 1),
            RADIO_HEART, RADIO_PART, RadioPartBlock.KIND);

    public static final Multiblock<ControlKind> PANEL_PATTERN = new Multiblock<>(ControlKind.pattern(), new BlockPos(0, 1, 0),
            PANEL_HEART, PANEL_PART, ControlPanelPartBlock.KIND);

    private Stations() {}

    static VoxelShape weatherShape(WeatherKind kind) {
        return switch (kind) {
            case MAST -> MAST_SHAPE;
            case ANEMOMETER -> ANEMOMETER_SHAPE;
            case SHELTER -> SHELTER_SHAPE;
            case GAUGE -> GAUGE_SHAPE;
        };
    }

    public static void register(IEventBus modBus, ModContainer container) {
        container.registerConfig(ModConfig.Type.SERVER, StationConfig.SPEC, "frostescalation-station-server.toml");
        BLOCKS.register(modBus);
        ITEMS.register(modBus);
        BLOCK_ENTITIES.register(modBus);
        MENUS.register(modBus);
        MultiblockGuide.add(MELTER_PATTERN, MELTER_HEART, "snow_melter", 1);
        MultiblockGuide.add(WEATHER_PATTERN, WEATHER_HEART, "weather_station", 1);
        MultiblockGuide.add(RadioKind::guide, RADIO_HEART, "radio_station", 2);
        MultiblockGuide.add(PANEL_PATTERN, PANEL_HEART, "control_panel", 3);
        modBus.addListener(Stations::addToTabs);
        modBus.addListener(Stations::capabilities);
        NeoForge.EVENT_BUS.addListener(Stations::commands);
    }

    /**
     * A point given in pixels of a machine's structure relative to the centre of its heart's floor (x east, y up, z to
     * the back, for a heart facing north), in world coordinates for the heart's real facing.
     */
    public static Vec3 point(BlockPos heart, Direction facing, double px, double py, double pz) {
        double x = px / 16, z = pz / 16;
        double wx, wz;
        switch (facing) {
            case EAST -> { wx = -z; wz = x; }
            case SOUTH -> { wx = -x; wz = -z; }
            case WEST -> { wx = z; wz = -x; }
            default -> { wx = x; wz = z; }
        }
        return new Vec3(heart.getX() + 0.5 + wx, heart.getY() + py / 16, heart.getZ() + 0.5 + wz);
    }

    private static void addToTabs(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey() != CreativeModeTabs.FUNCTIONAL_BLOCKS) return;
        for (DeferredItem<?> item : new DeferredItem<?>[] {MELTER_HEART_ITEM, MELTER_TANK_ITEM, MELTER_HOPPER_ITEM, WEATHER_HEART_ITEM,
                WEATHER_MAST_ITEM, ANEMOMETER_ITEM, INSTRUMENT_SHELTER_ITEM, SNOW_GAUGE_ITEM, RADIO_HEART_ITEM, MAST_FOOTING_ITEM,
                MAST_SECTION_ITEM, MAST_ANTENNA_ITEM, GUY_ANCHOR_ITEM, PANEL_HEART_ITEM, PANEL_DESK_ITEM, PANEL_SCREEN_ITEM}) {
            event.accept(item);
        }
    }

    private static <T> T panelAt(Level level, BlockPos pos, Function<ControlPanelBlockEntity, T> f) {
        return PANEL_PART.get().machineOf(level, pos) instanceof ControlPanelBlockEntity p ? f.apply(p) : null;
    }

    private static <T> T melterAt(Level level, BlockPos pos, Function<SnowMelterBlockEntity, T> f) {
        return MELTER_PART.get().machineOf(level, pos) instanceof SnowMelterBlockEntity m ? f.apply(m) : null;
    }

    /** The vat gives water; the hopper and the heart take snow; the firebrick takes fuel. */
    private static void capabilities(RegisterCapabilitiesEvent event) {
        event.registerBlockEntity(Capabilities.EnergyStorage.BLOCK, PANEL_BE.get(), (be, side) -> be.energy());
        event.registerBlock(Capabilities.EnergyStorage.BLOCK, (level, pos, state, be, side) ->
                state.getValue(ControlPanelPartBlock.KIND) == ControlKind.DESK ? panelAt(level, pos, ControlPanelBlockEntity::energy) : null,
                PANEL_PART.get());
        event.registerBlockEntity(Capabilities.FluidHandler.BLOCK, MELTER_BE.get(), (be, side) -> be.output());
        event.registerBlockEntity(Capabilities.ItemHandler.BLOCK, MELTER_BE.get(), (be, side) -> be.items());
        event.registerBlock(Capabilities.FluidHandler.BLOCK, (level, pos, state, be, side) ->
                state.getValue(SnowMelterPartBlock.KIND) == MelterKind.TANK ? melterAt(level, pos, SnowMelterBlockEntity::output) : null,
                MELTER_PART.get());
        event.registerBlock(Capabilities.ItemHandler.BLOCK, (level, pos, state, be, side) -> switch (state.getValue(SnowMelterPartBlock.KIND)) {
            case HOPPER -> melterAt(level, pos, SnowMelterBlockEntity::snowSide);
            case FIREBRICK, GRATE -> melterAt(level, pos, SnowMelterBlockEntity::fuelSide);
            default -> null;
        }, MELTER_PART.get());
    }

    /** /frost station melter info | snow &lt;mB&gt; — the nearest snow melter (operators, for tests). */
    private static void commands(RegisterCommandsEvent event) {
        event.getDispatcher().register(Commands.literal("frost").then(Commands.literal("station").requires(s -> s.hasPermission(2))
                .then(Commands.literal("build").then(Commands.argument("machine", StringArgumentType.word())
                        .then(Commands.argument("pos", BlockPosArgument.blockPos())
                                .then(Commands.argument("facing", StringArgumentType.word()).executes(Stations::build)))))
                .then(Commands.literal("radio").then(Commands.literal("info").executes(ctx -> {
                    RadioBlockEntity r = nearest(ctx, RadioBlockEntity.class);
                    if (r == null) return 0;
                    String text = "Radio " + r.getBlockPos().toShortString() + " | " + r.summary();
                    ctx.getSource().sendSuccess(() -> Component.literal(text), false);
                    return 1;
                })).then(Commands.literal("scan").executes(ctx -> {
                    RadioBlockEntity r = nearest(ctx, RadioBlockEntity.class);
                    if (r == null) return 0;
                    r.scan(ctx.getSource().getLevel());
                    ctx.getSource().sendSuccess(() -> Component.literal("Scanning"), false);
                    return 1;
                })))
                .then(Commands.literal("panel").then(Commands.literal("info").executes(ctx -> {
                    ControlPanelBlockEntity p = nearest(ctx, ControlPanelBlockEntity.class);
                    if (p == null) return 0;
                    String text = "Control panel " + p.getBlockPos().toShortString() + " | " + p.summary();
                    ctx.getSource().sendSuccess(() -> Component.literal(text), false);
                    return 1;
                })).then(Commands.literal("charge").executes(ctx -> {
                    ControlPanelBlockEntity p = nearest(ctx, ControlPanelBlockEntity.class);
                    if (p == null) return 0;
                    for (int k = 0; k < 1000 && p.energy().receiveEnergy(Integer.MAX_VALUE, false) > 0; k++) ;
                    ctx.getSource().sendSuccess(() -> Component.literal("Charged"), false);
                    return 1;
                })))
                .then(Commands.literal("weather").then(Commands.literal("info").executes(ctx -> {
                    WeatherStationBlockEntity w = nearest(ctx, WeatherStationBlockEntity.class);
                    if (w == null) return 0;
                    String text = "Weather station " + w.getBlockPos().toShortString() + " | " + w.summary();
                    ctx.getSource().sendSuccess(() -> Component.literal(text), false);
                    return 1;
                })))
                .then(Commands.literal("melter")
                        .then(Commands.literal("info").executes(ctx -> {
                            SnowMelterBlockEntity m = nearestMelter(ctx);
                            if (m == null) return 0;
                            String text = "Snow melter " + m.getBlockPos().toShortString() + " | " + m.summary();
                            ctx.getSource().sendSuccess(() -> Component.literal(text), false);
                            return 1;
                        }))
                        .then(Commands.literal("snow").then(Commands.argument("mb", IntegerArgumentType.integer(1, 1000000)).executes(ctx -> {
                            SnowMelterBlockEntity m = nearestMelter(ctx);
                            if (m == null) return 0;
                            m.addSnow(IntegerArgumentType.getInteger(ctx, "mb"));
                            ctx.getSource().sendSuccess(() -> Component.literal("Snow added"), false);
                            return 1;
                        }))))));
    }

    /** /frost station build &lt;melter|weather&gt; &lt;pos&gt; &lt;facing&gt;: places a machine with its heart at pos and forms it. */
    private static int build(CommandContext<CommandSourceStack> ctx) throws CommandSyntaxException {
        ServerLevel level = ctx.getSource().getLevel();
        BlockPos heart = BlockPosArgument.getLoadedBlockPos(ctx, "pos");
        Direction facing = Direction.byName(StringArgumentType.getString(ctx, "facing").toLowerCase(java.util.Locale.ROOT));
        if (facing == null || facing.getAxis().isVertical()) {
            ctx.getSource().sendFailure(Component.literal("facing must be north, east, south or west"));
            return 0;
        }
        String machine = StringArgumentType.getString(ctx, "machine");
        Multiblock<?> pattern;
        MachineHeartBlock block;
        switch (machine) {
            case "melter" -> {
                pattern = MELTER_PATTERN;
                block = MELTER_HEART.get();
            }
            case "weather" -> {
                pattern = WEATHER_PATTERN;
                block = WEATHER_HEART.get();
            }
            case "radio" -> {
                pattern = RADIO_PATTERN;
                block = RADIO_HEART.get();
            }
            case "panel" -> {
                pattern = PANEL_PATTERN;
                block = PANEL_HEART.get();
            }
            default -> {
                ctx.getSource().sendFailure(Component.literal("machine must be melter, weather, radio or panel"));
                return 0;
            }
        }
        for (Multiblock.Entry<?> e : pattern.entries()) {
            Multiblock.Kind kind = (Multiblock.Kind) e.kind();
            BlockPos at = Multiblock.toWorld(heart, facing, e.local());
            var state = kind.block().defaultBlockState();
            if (state.hasProperty(MastSectionBlock.RED)) state = state.setValue(MastSectionBlock.RED, Math.floorMod(at.getY(), 2) == 0);
            level.setBlock(at, state, Block.UPDATE_ALL);
        }
        if (machine.equals("radio")) {
            // two sections more and the antenna on top
            BlockPos top = Multiblock.toWorld(heart, facing, new BlockPos(0, RadioKind.MIN_SECTIONS + 1, 1));
            for (int k = 0; k < 2; k++) {
                BlockPos at = top.above(k);
                level.setBlock(at, MAST_SECTION.get().defaultBlockState().setValue(MastSectionBlock.RED, Math.floorMod(at.getY(), 2) == 0),
                        Block.UPDATE_ALL);
            }
            level.setBlock(top.above(2), MAST_ANTENNA.get().defaultBlockState(), Block.UPDATE_ALL);
        }
        level.setBlock(heart, block.defaultBlockState().setValue(MachineHeartBlock.FACING, facing), Block.UPDATE_ALL);
        pattern.form(level, heart, facing);
        if (level.getBlockEntity(heart) instanceof dev.frostbound.escalation.heating.FormedMachine m) m.onFormed();
        ctx.getSource().sendSuccess(() -> Component.literal("Built " + machine + " at " + heart.toShortString()), true);
        return 1;
    }

    @javax.annotation.Nullable
    private static <T> T nearest(CommandContext<CommandSourceStack> ctx, Class<T> type) {
        ServerLevel level = ctx.getSource().getLevel();
        Vec3 at = ctx.getSource().getPosition();
        BlockPos c = BlockPos.containing(at);
        T best = null;
        double bestD = Double.MAX_VALUE;
        for (BlockPos p : BlockPos.betweenClosed(c.offset(-32, -12, -32), c.offset(32, 12, 32))) {
            var be = level.getBlockEntity(p);
            if (type.isInstance(be)) {
                double d = p.distToCenterSqr(at);
                if (d < bestD) {
                    bestD = d;
                    best = type.cast(be);
                }
            }
        }
        if (best == null) ctx.getSource().sendFailure(Component.literal("Nothing like that within 32 blocks"));
        return best;
    }

    private static SnowMelterBlockEntity nearestMelter(CommandContext<CommandSourceStack> ctx) {
        ServerLevel level = ctx.getSource().getLevel();
        Vec3 at = ctx.getSource().getPosition();
        BlockPos c = BlockPos.containing(at);
        SnowMelterBlockEntity best = null;
        double bestD = Double.MAX_VALUE;
        for (BlockPos p : BlockPos.betweenClosed(c.offset(-32, -12, -32), c.offset(32, 12, 32))) {
            if (level.getBlockEntity(p) instanceof SnowMelterBlockEntity m) {
                double d = p.distToCenterSqr(at);
                if (d < bestD) {
                    bestD = d;
                    best = m;
                }
            }
        }
        if (best == null) ctx.getSource().sendFailure(Component.literal("No snow melter within 32 blocks"));
        return best;
    }
}
