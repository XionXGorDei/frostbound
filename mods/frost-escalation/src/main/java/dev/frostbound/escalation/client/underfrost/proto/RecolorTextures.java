package dev.frostbound.escalation.client.underfrost.proto;

import java.io.IOException;
import java.io.InputStream;
import java.util.Arrays;
import java.util.List;

import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.logging.LogUtils;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.client.renderer.texture.TextureManager;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManager;

/**
 * The prototype mobs wear vanilla textures recoloured into the cold, built in memory at every resource reload: the
 * brightness of each pixel picks a colour from a ramp, so all of vanilla's shading and detail stay, only the colours
 * change. Nothing of vanilla is shipped in the mod, and a resource pack that restyles the vanilla mob restyles ours too.
 * An optional accent ramp takes the "green" pixels (the vines on the iron golem) for patina or frost.
 */
public final class RecolorTextures {
    private record Spec(ResourceLocation target, ResourceLocation source, int[] ramp, int[] accent) {}

    public static final ResourceLocation NITROGEN_SLIME = dyn("nitrogen_slime");
    public static final ResourceLocation FROST_SPIRIT = dyn("frost_spirit");
    public static final ResourceLocation NITROGEN_STRIDER = dyn("nitrogen_strider");
    public static final ResourceLocation LURKER = dyn("lurker");
    public static final ResourceLocation CRYO_MITE = dyn("cryo_mite");
    public static final ResourceLocation OLD_KEEPER = dyn("old_keeper");
    public static final ResourceLocation HEART_GOLEM = dyn("heart_golem");
    public static final ResourceLocation WINTER_HEART = dyn("winter_heart");
    /** Glow of the heart in the golem's chest (drawn here, not recoloured). */
    public static final ResourceLocation HEART_GOLEM_GLOW = dyn("heart_golem_glow");

    private static final List<Spec> SPECS = List.of(
            new Spec(NITROGEN_SLIME, mc("slime/slime"), ramp(0x0E2A44, 0x1F6E9E, 0x4FC3E8, 0xA8F0FF, 0xF2FEFF), null),
            new Spec(FROST_SPIRIT, mc("illager/vex"), ramp(0x1A2550, 0x4A6FB5, 0x9CC8FF, 0xE6F6FF), null),
            new Spec(NITROGEN_STRIDER, mc("strider/strider"), ramp(0x10203A, 0x2C5A86, 0x6FA9CF, 0xBFE9FF, 0xEEFBFF), null),
            new Spec(LURKER, mc("guardian"), ramp(0x08121F, 0x1D3149, 0x46658A, 0x8FB8DD, 0xDDF6FF), null),
            new Spec(CRYO_MITE, mc("silverfish"), ramp(0x221A48, 0x4E40A0, 0x8E7FDA, 0xD9CFFF), null),
            new Spec(OLD_KEEPER, mc("iron_golem/iron_golem"), ramp(0x3A2210, 0x7A4521, 0xB87333, 0xE0A070, 0xF6D2A8),
                    ramp(0x23493E, 0x4F9A80, 0x8FD9BF)),
            new Spec(HEART_GOLEM, mc("iron_golem/iron_golem"), ramp(0x1C3561, 0x4C7BB5, 0x8DB4E2, 0xCFE6FF, 0xF4FBFF),
                    ramp(0xBFE6FF, 0xF2FBFF, 0xFFFFFF)),
            new Spec(WINTER_HEART, mc("end_crystal/end_crystal"), ramp(0x123056, 0x3F86C8, 0x9FDFFF, 0xFFFFFF), null));

    private RecolorTextures() {}

    private static ResourceLocation dyn(String name) {
        return FrostEscalation.id("textures/dynamic/" + name + ".png");
    }

    private static ResourceLocation mc(String path) {
        return ResourceLocation.withDefaultNamespace("textures/entity/" + path + ".png");
    }

    private static int[] ramp(int... colors) {
        return colors;
    }

    public static void reload(ResourceManager resources) {
        TextureManager textures = Minecraft.getInstance().getTextureManager();
        for (Spec spec : SPECS) {
            try (InputStream in = resources.open(spec.source()); NativeImage source = NativeImage.read(in)) {
                textures.register(spec.target(), new DynamicTexture(recolor(source, spec)));
            } catch (IOException e) {
                LogUtils.getLogger().warn("Underfrost prototype texture {} not built: {}", spec.target(), e.toString());
            }
        }
        textures.register(HEART_GOLEM_GLOW, new DynamicTexture(heartGlow()));
    }

    private static NativeImage recolor(NativeImage source, Spec spec) {
        int w = source.getWidth();
        int h = source.getHeight();
        float[] lums = new float[w * h];
        int n = 0;
        for (int y = 0; y < h; y++) {
            for (int x = 0; x < w; x++) {
                int c = source.getPixelRGBA(x, y);
                if ((c >>> 24) > 8) lums[n++] = lum(c);
            }
        }
        float[] sorted = Arrays.copyOf(lums, n);
        Arrays.sort(sorted);
        float lo = n > 0 ? sorted[(int) (n * 0.02f)] : 0f;
        float hi = n > 0 ? sorted[Math.max(0, (int) (n * 0.98f) - 1)] : 1f;
        if (hi - lo < 0.05f) hi = lo + 0.05f;
        NativeImage out = new NativeImage(w, h, true);
        for (int y = 0; y < h; y++) {
            for (int x = 0; x < w; x++) {
                int c = source.getPixelRGBA(x, y);
                int a = c >>> 24;
                if (a == 0) {
                    out.setPixelRGBA(x, y, 0);
                    continue;
                }
                float t = Math.min(1f, Math.max(0f, (lum(c) - lo) / (hi - lo)));
                int[] ramp = spec.accent() != null && isGreen(c) ? spec.accent() : spec.ramp();
                int rgb = sample(ramp, t);
                // NativeImage is ABGR
                out.setPixelRGBA(x, y, (a << 24) | ((rgb & 0xFF) << 16) | (rgb & 0xFF00) | ((rgb >> 16) & 0xFF));
            }
        }
        return out;
    }

    private static float lum(int abgr) {
        int r = abgr & 0xFF;
        int g = (abgr >> 8) & 0xFF;
        int b = (abgr >> 16) & 0xFF;
        return (0.299f * r + 0.587f * g + 0.114f * b) / 255f;
    }

    private static boolean isGreen(int abgr) {
        int r = abgr & 0xFF;
        int g = (abgr >> 8) & 0xFF;
        int b = (abgr >> 16) & 0xFF;
        return g > r * 1.15f && g > b * 1.05f && g > 40;
    }

    private static int sample(int[] ramp, float t) {
        float f = t * (ramp.length - 1);
        int i = Math.min(ramp.length - 2, (int) f);
        float k = f - i;
        int a = ramp[i];
        int b = ramp[i + 1];
        int r = (int) (((a >> 16) & 0xFF) * (1 - k) + ((b >> 16) & 0xFF) * k);
        int g = (int) (((a >> 8) & 0xFF) * (1 - k) + ((b >> 8) & 0xFF) * k);
        int bl = (int) ((a & 0xFF) * (1 - k) + (b & 0xFF) * k);
        return (r << 16) | (g << 8) | bl;
    }

    /** 128x128 like the iron golem: a glowing heart on the front of the chest (box at 0,40, 18x12x11) and eyes. */
    private static NativeImage heartGlow() {
        NativeImage img = new NativeImage(128, 128, true);
        int[][] heart = {
                {0, 1, 1, 1, 1, 0},
                {1, 2, 2, 2, 2, 1},
                {1, 2, 3, 3, 2, 1},
                {1, 2, 3, 3, 2, 1},
                {1, 2, 2, 2, 2, 1},
                {0, 1, 1, 1, 1, 0}};
        int[] colors = {0, 0x9FDFFF, 0xD8F6FF, 0xFFFFFF};
        for (int y = 0; y < 6; y++) {
            for (int x = 0; x < 6; x++) {
                int v = heart[y][x];
                if (v == 0) continue;
                int rgb = colors[v];
                img.setPixelRGBA(17 + x, 54 + y, 0xFF000000 | ((rgb & 0xFF) << 16) | (rgb & 0xFF00) | ((rgb >> 16) & 0xFF));
            }
        }
        return img;
    }
}
