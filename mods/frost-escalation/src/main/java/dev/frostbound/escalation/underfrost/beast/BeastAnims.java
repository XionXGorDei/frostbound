package dev.frostbound.escalation.underfrost.beast;

import net.minecraft.world.entity.LivingEntity;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.animation.AnimatableManager;
import software.bernie.geckolib.animation.AnimationController;
import software.bernie.geckolib.animation.PlayState;
import software.bernie.geckolib.animation.RawAnimation;

/**
 * The animation set every beast of the Underfrost shares: "idle" and "move" loop on the main controller, "attack" (and
 * any extra one-shot) is triggered from the server on the action controller. Names follow the animation files written
 * by tools/mobs (animation.&lt;mob&gt;.&lt;name&gt;).
 */
public final class BeastAnims {
    public static final String MAIN = "main";
    public static final String ACTION = "action";

    private BeastAnims() {}

    public static <T extends LivingEntity & GeoEntity> void standard(T mob, String name, AnimatableManager.ControllerRegistrar controllers,
                                                                      String... oneShots) {
        RawAnimation idle = RawAnimation.begin().thenLoop("animation." + name + ".idle");
        RawAnimation move = RawAnimation.begin().thenLoop("animation." + name + ".move");
        controllers.add(new AnimationController<>(mob, MAIN, 5, state -> state.setAndContinue(state.isMoving() ? move : idle)));
        AnimationController<T> action = new AnimationController<>(mob, ACTION, 0, state -> PlayState.STOP);
        action.triggerableAnim("attack", RawAnimation.begin().thenPlay("animation." + name + ".attack"));
        for (String extra : oneShots) {
            action.triggerableAnim(extra, RawAnimation.begin().thenPlay("animation." + name + "." + extra));
        }
        controllers.add(action);
    }

    /** Main controller driven by the mob itself (for state machines such as the chained blaze). */
    public static <T extends LivingEntity & GeoEntity> void custom(T mob, AnimationController.AnimationStateHandler<T> handler,
                                                                    AnimatableManager.ControllerRegistrar controllers, String name,
                                                                    String... oneShots) {
        controllers.add(new AnimationController<>(mob, MAIN, 5, handler));
        AnimationController<T> action = new AnimationController<>(mob, ACTION, 0, state -> PlayState.STOP);
        for (String extra : oneShots) {
            action.triggerableAnim(extra, RawAnimation.begin().thenPlay("animation." + name + "." + extra));
        }
        controllers.add(action);
    }
}
