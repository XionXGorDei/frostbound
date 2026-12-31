package dev.frostbound.escalation.underfrost.beast;

import dev.frostbound.escalation.FrostEscalation;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.LivingEntity;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animation.AnimatableManager;
import software.bernie.geckolib.animation.AnimationController;
import software.bernie.geckolib.animation.PlayState;
import software.bernie.geckolib.animation.RawAnimation;

/**
 * The animation set every beast of the Underfrost shares: "idle" and "move" loop on the main controller and "death" holds
 * its last pose there while the beast dies; "attack", "hurt" (a recoil on every blow that does not kill) and any extra
 * one-shot are triggered from the server on the action controller. Names follow the animation files written by
 * tools/mobs (animation.&lt;mob&gt;.&lt;name&gt;).
 */
public final class BeastAnims {
    public static final String MAIN = "main";
    public static final String ACTION = "action";

    private BeastAnims() {}

    public static <T extends LivingEntity & GeoEntity> void standard(T mob, String name, AnimatableManager.ControllerRegistrar controllers,
                                                                      String... oneShots) {
        RawAnimation idle = RawAnimation.begin().thenLoop("animation." + name + ".idle");
        RawAnimation move = RawAnimation.begin().thenLoop("animation." + name + ".move");
        RawAnimation death = death(name);
        controllers.add(new AnimationController<>(mob, MAIN, 5,
                state -> state.setAndContinue(mob.isDeadOrDying() ? death : state.isMoving() ? move : idle)));
        AnimationController<T> action = actions(mob, name, oneShots);
        action.triggerableAnim("attack", RawAnimation.begin().thenPlay("animation." + name + ".attack"));
        controllers.add(action);
    }

    /** Main controller driven by the mob itself (for state machines such as the chained blaze). */
    public static <T extends LivingEntity & GeoEntity> void custom(T mob, AnimationController.AnimationStateHandler<T> handler,
                                                                    AnimatableManager.ControllerRegistrar controllers, String name,
                                                                    String... oneShots) {
        controllers.add(new AnimationController<>(mob, MAIN, 5, handler));
        controllers.add(actions(mob, name, oneShots));
    }

    /** The death animation of a beast: played once, its last pose held until the body is gone. */
    public static RawAnimation death(String name) {
        return RawAnimation.begin().thenPlayAndHold("animation." + name + ".death");
    }

    private static <T extends LivingEntity & GeoEntity> AnimationController<T> actions(T mob, String name, String... oneShots) {
        AnimationController<T> action = new AnimationController<>(mob, ACTION, 0, state -> PlayState.STOP);
        action.triggerableAnim("hurt", RawAnimation.begin().thenPlay("animation." + name + ".hurt"));
        for (String extra : oneShots) {
            action.triggerableAnim(extra, RawAnimation.begin().thenPlay("animation." + name + "." + extra));
        }
        return action;
    }

    /** Every blow that lands and does not kill makes a beast recoil (a killing blow goes straight to its death). */
    public static void onDamage(LivingDamageEvent.Post event) {
        LivingEntity entity = event.getEntity();
        if (entity instanceof GeoEntity geo && !entity.isDeadOrDying() && event.getNewDamage() > 0
                && BuiltInRegistries.ENTITY_TYPE.getKey(entity.getType()).getNamespace().equals(FrostEscalation.MODID)) {
            geo.triggerAnim(ACTION, "hurt");
        }
    }
}
