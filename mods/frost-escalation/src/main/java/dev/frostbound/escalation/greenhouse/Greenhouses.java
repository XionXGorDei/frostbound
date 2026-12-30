package dev.frostbound.escalation.greenhouse;

import java.util.Locale;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.context.CommandContext;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.coordinates.BlockPosArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.phys.Vec3;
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
 * The greenhouse: a climate controller makes the closed room it stands in a greenhouse; grow lamps, sprinklers and
 * the humidifier help it. Crops grow only in greenhouses. Design and numbers: docs/greenhouse.md.
 */
public final class Greenhouses {
    public static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(FrostEscalation.MODID);
    public static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(FrostEscalation.MODID);
    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, FrostEscalation.MODID);
    public static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(Registries.MENU, FrostEscalation.MODID);

    public static final DeferredBlock<ClimateControllerBlock> CONTROLLER = BLOCKS.registerBlock("climate_controller",
            ClimateControllerBlock::new, BlockBehaviour.Properties.of().mapColor(MapColor.GOLD).strength(2f, 6f).sound(SoundType.COPPER)
                    .noOcclusion().lightLevel(s -> 3));
    public static final DeferredBlock<GrowLampBlock> GROW_LAMP = BLOCKS.registerBlock("grow_lamp", GrowLampBlock::new,
            BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_PURPLE).strength(1f, 3f).sound(SoundType.COPPER).noOcclusion()
                    .lightLevel(s -> 15));
    public static final DeferredBlock<SprinklerBlock> SPRINKLER = BLOCKS.registerBlock("sprinkler", SprinklerBlock::new,
            BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_ORANGE).strength(1.5f, 3f).sound(SoundType.COPPER).noOcclusion());
    public static final DeferredBlock<HumidifierBlock> HUMIDIFIER = BLOCKS.registerBlock("humidifier", HumidifierBlock::new,
            BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_ORANGE).strength(2f, 6f).sound(SoundType.COPPER).noOcclusion());

    public static final DeferredItem<BlockItem> CONTROLLER_ITEM = ITEMS.registerItem("climate_controller",
            p -> new dev.frostbound.escalation.heating.MachineHeartItem(CONTROLLER.get(), p));
    public static final DeferredItem<BlockItem> GROW_LAMP_ITEM = ITEMS.registerSimpleBlockItem(GROW_LAMP);
    public static final DeferredItem<BlockItem> SPRINKLER_ITEM = ITEMS.registerSimpleBlockItem(SPRINKLER);
    public static final DeferredItem<BlockItem> HUMIDIFIER_ITEM = ITEMS.registerSimpleBlockItem(HUMIDIFIER);

    @SuppressWarnings("DataFlowIssue")
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<ClimateControllerBlockEntity>> CONTROLLER_BE =
            BLOCK_ENTITIES.register("climate_controller", () -> BlockEntityType.Builder.of(ClimateControllerBlockEntity::new, CONTROLLER.get()).build(null));
    @SuppressWarnings("DataFlowIssue")
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<SprinklerBlockEntity>> SPRINKLER_BE =
            BLOCK_ENTITIES.register("sprinkler", () -> BlockEntityType.Builder.of(SprinklerBlockEntity::new, SPRINKLER.get()).build(null));
    @SuppressWarnings("DataFlowIssue")
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<HumidifierBlockEntity>> HUMIDIFIER_BE =
            BLOCK_ENTITIES.register("humidifier", () -> BlockEntityType.Builder.of(HumidifierBlockEntity::new, HUMIDIFIER.get()).build(null));

    public static final DeferredHolder<MenuType<?>, MenuType<ClimateMenu>> MENU =
            MENUS.register("climate_controller", () -> IMenuTypeExtension.create(ClimateMenu::new));

    private Greenhouses() {}

    public static void register(IEventBus modBus, ModContainer container) {
        container.registerConfig(ModConfig.Type.SERVER, GreenhouseConfig.SPEC, "frostescalation-greenhouse-server.toml");
        BLOCKS.register(modBus);
        ITEMS.register(modBus);
        BLOCK_ENTITIES.register(modBus);
        MENUS.register(modBus);
        modBus.addListener(Greenhouses::addToTabs);
        modBus.addListener(Greenhouses::capabilities);
        GreenhouseZones.register();
        NeoForge.EVENT_BUS.addListener(Greenhouses::commands);
    }

    private static void addToTabs(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey() != CreativeModeTabs.FUNCTIONAL_BLOCKS) return;
        event.accept(CONTROLLER_ITEM);
        event.accept(GROW_LAMP_ITEM);
        event.accept(SPRINKLER_ITEM);
        event.accept(HUMIDIFIER_ITEM);
    }

    private static void capabilities(RegisterCapabilitiesEvent event) {
        event.registerBlockEntity(Capabilities.FluidHandler.BLOCK, SPRINKLER_BE.get(), (be, side) -> be.tank());
        event.registerBlockEntity(Capabilities.FluidHandler.BLOCK, HUMIDIFIER_BE.get(), (be, side) -> be.tank());
    }

    /** /frost greenhouse info | tier &lt;1-3&gt; — the nearest climate controller (operators, for tests). */
    private static void commands(RegisterCommandsEvent event) {
        event.getDispatcher().register(Commands.literal("frost").then(Commands.literal("greenhouse").requires(s -> s.hasPermission(2))
                .then(Commands.literal("info").executes(ctx -> {
                    ClimateControllerBlockEntity be = nearest(ctx);
                    if (be == null) {
                        ctx.getSource().sendFailure(Component.literal("No climate controller within 32 blocks"));
                        return 0;
                    }
                    String text = "Greenhouse " + be.getBlockPos().toShortString() + " | " + be.summary();
                    ctx.getSource().sendSuccess(() -> Component.literal(text), false);
                    return 1;
                }))
                .then(Commands.literal("randomtick").then(Commands.argument("from", BlockPosArgument.blockPos())
                        .then(Commands.argument("to", BlockPosArgument.blockPos())
                                .then(Commands.argument("times", IntegerArgumentType.integer(1, 10000)).executes(ctx -> {
                                    // random ticks for every block in a box: tests growth without a player nearby
                                    ServerLevel level = ctx.getSource().getLevel();
                                    BlockPos a = BlockPosArgument.getLoadedBlockPos(ctx, "from"), b = BlockPosArgument.getLoadedBlockPos(ctx, "to");
                                    int times = IntegerArgumentType.getInteger(ctx, "times");
                                    for (int i = 0; i < times; i++) {
                                        for (BlockPos p : BlockPos.betweenClosed(a, b)) {
                                            var s = level.getBlockState(p);
                                            if (s.isRandomlyTicking()) s.randomTick(level, p, level.random);
                                        }
                                    }
                                    ctx.getSource().sendSuccess(() -> Component.literal("Random-ticked " + times + " times"), true);
                                    return 1;
                                })))))
                .then(Commands.literal("tier").then(Commands.argument("tier", IntegerArgumentType.integer(1, 3)).executes(ctx -> {
                    ClimateControllerBlockEntity be = nearest(ctx);
                    if (be == null) return 0;
                    be.setTier(IntegerArgumentType.getInteger(ctx, "tier"));
                    ctx.getSource().sendSuccess(() -> Component.literal(String.format(Locale.ROOT, "Greenhouse tier %d", be.tier())), true);
                    return 1;
                })))));
    }

    private static ClimateControllerBlockEntity nearest(CommandContext<CommandSourceStack> ctx) {
        ServerLevel level = ctx.getSource().getLevel();
        Vec3 at = ctx.getSource().getPosition();
        BlockPos c = BlockPos.containing(at);
        ClimateControllerBlockEntity best = null;
        double bestD = Double.MAX_VALUE;
        for (BlockPos p : BlockPos.betweenClosed(c.offset(-32, -12, -32), c.offset(32, 12, 32))) {
            if (level.getBlockEntity(p) instanceof ClimateControllerBlockEntity be) {
                double d = p.distToCenterSqr(at);
                if (d < bestD) {
                    bestD = d;
                    best = be;
                }
            }
        }
        return best;
    }
}
