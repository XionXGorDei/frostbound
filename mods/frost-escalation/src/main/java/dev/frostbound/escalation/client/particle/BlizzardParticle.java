package dev.frostbound.escalation.client.particle;

import org.joml.Vector3f;

import com.mojang.blaze3d.vertex.VertexConsumer;

import dev.frostbound.escalation.client.BlizzardFx;
import net.minecraft.client.Camera;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.util.Mth;
import net.minecraft.world.level.levelgen.Heightmap;

/**
 * Every blizzard particle: one class, behaviour picked by kind. Flakes follow the shared wind, die when they hit the
 * ground or a roof, and are lit by the world like vanilla particles (white by day, dim blue at night, warm by a fire).
 */
public class BlizzardParticle extends TextureSheetParticle {
    public enum Kind { SNOW, FLAKE, STREAK, CRYSTAL, DRIFT, BREATH }

    private final Kind kind;
    private final SpriteSet sprites;
    private final int phase;
    private float baseAlpha;
    private float baseSize;
    private double windScale;
    private double fall;

    protected BlizzardParticle(ClientLevel level, double x, double y, double z, double xd, double yd, double zd, Kind kind, SpriteSet sprites) {
        super(level, x, y, z);
        this.kind = kind;
        this.sprites = sprites;
        this.xd = xd;
        this.yd = yd;
        this.zd = zd;
        this.hasPhysics = false;
        this.gravity = 0f;
        this.friction = 1f;
        this.phase = random.nextInt(64);
        switch (kind) {
            case SNOW -> setup(40 + random.nextInt(30), 0.035f + random.nextFloat() * 0.03f, 0.95f, 0.85 + random.nextDouble() * 0.25, -0.06 - random.nextDouble() * 0.05);
            case FLAKE -> setup(40 + random.nextInt(20), 0.05f + random.nextFloat() * 0.03f, 1f, 0.8 + random.nextDouble() * 0.2, -0.05 - random.nextDouble() * 0.03);
            case STREAK -> setup(18 + random.nextInt(12), 0.06f + random.nextFloat() * 0.04f, 0.85f, 1.1 + random.nextDouble() * 0.2, -0.1);
            case CRYSTAL -> setup(50 + random.nextInt(30), 0.025f + random.nextFloat() * 0.015f, 1f, 0.9 + random.nextDouble() * 0.2, -0.07);
            case DRIFT -> setup(14 + random.nextInt(8), 0.25f + random.nextFloat() * 0.25f, 0.75f, 1.3 + random.nextDouble() * 0.3, 0);
            case BREATH -> setup(18 + random.nextInt(8), 0.06f + random.nextFloat() * 0.02f, 0.8f, 0, 0);
        }
        if (kind == Kind.FLAKE || kind == Kind.CRYSTAL) {
            setSprite(sprites.get(0, 3));
        } else if (kind == Kind.DRIFT || kind == Kind.BREATH) {
            setSpriteFromAge(sprites);
        } else {
            pickSprite(sprites);
        }
        // Cold cyan cast, matching the fog hue (vanilla's bluish sky light alone turns distant flakes pinkish-grey);
        // during a Frost Night the snow takes a lavender cast.
        float siege = BlizzardFx.siege();
        if (kind != Kind.CRYSTAL) setColor(0.9f - 0.1f * siege, 0.96f - 0.18f * siege, 1f);
        alpha = 0f;
    }

    private void setup(int lifetime, float size, float alpha, double windScale, double fall) {
        this.lifetime = lifetime;
        this.quadSize = size;
        this.baseSize = size;
        this.baseAlpha = alpha;
        this.windScale = windScale;
        this.fall = fall;
    }

    @Override
    public void tick() {
        xo = x;
        yo = y;
        zo = z;
        oRoll = roll;
        if (age++ >= lifetime) {
            remove();
            return;
        }
        if (kind == Kind.BREATH) {
            // a warm puff: slows down, rises a little, gets carried off by the wind and swells
            xd = xd * 0.9 + BlizzardFx.windX() * 0.012;
            zd = zd * 0.9 + BlizzardFx.windZ() * 0.012;
            yd = yd * 0.9 + 0.0015;
            quadSize = baseSize * (1f + 1.6f * age / lifetime);
        } else {
            double response = kind == Kind.DRIFT ? 0.25 : 0.12;
            xd += (BlizzardFx.windX() * windScale - xd) * response;
            zd += (BlizzardFx.windZ() * windScale - zd) * response;
            yd += (fall - yd) * 0.1;
        }
        double wobble = kind == Kind.SNOW || kind == Kind.FLAKE ? Math.sin((age + phase) * 0.3) * 0.015 : 0;
        move(xd + wobble, yd, zd - wobble);
        if (kind != Kind.BREATH && y < level.getHeight(Heightmap.Types.MOTION_BLOCKING, Mth.floor(x), Mth.floor(z))) {
            remove();
            return;
        }
        alpha = baseAlpha * fade();
        switch (kind) {
            case FLAKE -> setSprite(sprites.get(((age + phase) / 3) % 4, 3)); // face-on, tilted, edge-on, tilted
            case CRYSTAL -> {
                int t = (age + phase) % 24; // a short glint about once a second
                setSprite(sprites.get(t < 21 ? 0 : t - 20, 3));
            }
            case DRIFT, BREATH -> setSpriteFromAge(sprites);
            default -> {
            }
        }
    }

    private float fade() {
        float in = Math.min(1f, age / (kind == Kind.BREATH ? 2f : 5f));
        float outTicks = kind == Kind.DRIFT || kind == Kind.BREATH ? lifetime * 0.5f : 8f;
        float out = Math.min(1f, (lifetime - age) / outTicks);
        return Mth.clamp(Math.min(in, out), 0f, 1f);
    }

    @Override
    public void render(VertexConsumer buffer, Camera camera, float partialTicks) {
        if (kind == Kind.STREAK) {
            // Roll the streak along its motion as seen from the camera: this is what sells the speed.
            Vector3f v = camera.rotation().transformInverse(new Vector3f((float) xd, (float) yd, (float) zd));
            roll = oRoll = (float) Math.atan2(v.y, v.x);
        }
        super.render(buffer, camera, partialTicks);
    }

    @Override
    public ParticleRenderType getRenderType() {
        return ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;
    }

    public record Provider(Kind kind, SpriteSet sprites) implements ParticleProvider<SimpleParticleType> {
        @Override
        public Particle createParticle(SimpleParticleType type, ClientLevel level, double x, double y, double z, double xd, double yd, double zd) {
            return new BlizzardParticle(level, x, y, z, xd, yd, zd, kind, sprites);
        }
    }
}
