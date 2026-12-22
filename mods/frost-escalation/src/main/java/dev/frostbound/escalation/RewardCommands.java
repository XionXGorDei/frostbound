package dev.frostbound.escalation;

import java.util.List;

import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;

/** Runs configured reward commands for a player (e.g. Pufferfish's Skills experience). */
public final class RewardCommands {
    private RewardCommands() {}

    public static void run(ServerPlayer player, List<? extends String> commands) {
        MinecraftServer server = player.getServer();
        if (server == null || commands.isEmpty()) return;
        String name = player.getGameProfile().getName();
        for (String command : commands) {
            if (command.isBlank()) continue;
            server.getCommands().performPrefixedCommand(
                    server.createCommandSourceStack().withSuppressedOutput(), command.replace("{player}", name));
        }
    }
}
