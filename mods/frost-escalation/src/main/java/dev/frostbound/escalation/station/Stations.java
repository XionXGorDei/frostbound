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

    public static final DeferredItem<BlockItem> MELTER_HEART_ITEM = ITEMS.registerItem("snow_melter",
            p -> new MachineHeartItem(MELTER_HEART.get(), p), new Item.Properties().rarity(Rarity.UNCOMMON));
    public static final DeferredItem<BlockItem> MELTER_TANK_ITEM = ITEMS.registerSimpleBlockItem(MELTER_TANK);
    public static final DeferredItem<BlockItem> MELTER_HOPPER_ITEM = ITEMS.registerSimpleBlockItem(MELTER_HOPPER);

    @SuppressWarnings("DataFlowIssue")
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<SnowMelterBlockEntity>> MELTER_BE = BLOCK_ENTITIES.register(
            "snow_melter", () -> BlockEntityType.Builder.of(SnowMelterBlockEntity::new, MELTER_HEART.get()).build(null));

    public static final DeferredHolder<MenuType<?>, MenuType<SnowMelterMenu>> MELTER_MENU =
            MENUS.register("snow_melter", () -> IMenuTypeExtension.create(SnowMelterMenu::new));

    public static final Multiblock<MelterKind> MELTER_PATTERN = new Multiblock<>(MelterKind.pattern(), new BlockPos(0, 1, 1),
            MELTER_HEART, MELTER_PART, SnowMelterPartBlock.KIND);

    private Stations() {}

    public static void register(IEventBus modBus, ModContainer container) {
        container.registerConfig(ModConfig.Type.SERVER, StationConfig.SPEC, "frostescalation-station-server.toml");
        BLOCKS.register(modBus);
        ITEMS.register(modBus);
        BLOCK_ENTITIES.register(modBus);
        MENUS.register(modBus);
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
        for (DeferredItem<?> item : new DeferredItem<?>[] {MELTER_HEART_ITEM, MELTER_TANK_ITEM, MELTER_HOPPER_ITEM}) event.accept(item);
    }

    private static <T> T melterAt(Level level, BlockPos pos, Function<SnowMelterBlockEntity, T> f) {
        return MELTER_PART.get().machineOf(level, pos) instanceof SnowMelterBlockEntity m ? f.apply(m) : null;
    }

    /** The vat gives water; the hopper and the heart take snow; the firebrick takes fuel. */
    private static void capabilities(RegisterCapabilitiesEvent event) {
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
                .then(Commands.literal("build").then(Commands.argument("pos", BlockPosArgument.blockPos())
                        .then(Commands.argument("facing", StringArgumentType.word()).executes(Stations::buildMelter))))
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

    /** /frost station build &lt;pos&gt; &lt;facing&gt;: places a snow melter with its heart at pos and forms it. */
    private static int buildMelter(CommandContext<CommandSourceStack> ctx) throws CommandSyntaxException {
        ServerLevel level = ctx.getSource().getLevel();
        BlockPos heart = BlockPosArgument.getLoadedBlockPos(ctx, "pos");
        Direction facing = Direction.byName(StringArgumentType.getString(ctx, "facing").toLowerCase(java.util.Locale.ROOT));
        if (facing == null || facing.getAxis().isVertical()) {
            ctx.getSource().sendFailure(Component.literal("facing must be north, east, south or west"));
            return 0;
        }
        for (Multiblock.Entry<MelterKind> e : MELTER_PATTERN.entries()) {
            level.setBlock(Multiblock.toWorld(heart, facing, e.local()), e.kind().block().defaultBlockState(), Block.UPDATE_ALL);
        }
        level.setBlock(heart, MELTER_HEART.get().defaultBlockState().setValue(MachineHeartBlock.FACING, facing), Block.UPDATE_ALL);
        MELTER_PATTERN.form(level, heart, facing);
        if (level.getBlockEntity(heart) instanceof SnowMelterBlockEntity m) m.onFormed();
        ctx.getSource().sendSuccess(() -> Component.literal("Built a snow melter at " + heart.toShortString()), true);
        return 1;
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
