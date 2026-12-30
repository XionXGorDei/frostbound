#!/usr/bin/env python3
"""Sounds of the Underfrost beasts.

Voices are vanilla sound files re-pitched and mixed (sounds.json points at them, nothing of vanilla is copied, so a
resource pack that changes the vanilla sounds changes these too): a lurker grunts like a guardian dragged out of the
water an octave down, the body of ice breathes like a ravager at half speed. What has no vanilla voice is synthesised
here: cracking ice, crystal chimes, the heart's thump, the shattering of its shell and the rumble of the body rising.

Usage: python sounds.py [--force]
Writes assets/frostescalation/sounds/beast/*.ogg (only missing files unless --force: re-encoding gives new bytes even
for the same sound), merges the "beast.*" events into sounds.json and their subtitles into the lang files. The event
names must match BeastSounds.java. Needs ffmpeg with libvorbis.
"""
import json
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from blizzard_sound import SR, band, shaped_noise, write_ogg  # noqa: E402
from underfrost_sound import normalise, ping  # noqa: E402

ASSETS = os.path.join(os.path.dirname(os.path.dirname(HERE)), "mods", "frost-escalation", "src", "main", "resources",
                      "assets", "frostescalation")


# ------------------------------------------------------------------ synthesised
def _t(seconds):
    return np.arange(int(SR * seconds)) / SR


def ice_crack(seed):
    """Ice giving way: a run of sharp clicks, a couple of high pings, a short hiss."""
    rng = np.random.default_rng(seed)
    t = _t(0.5)
    x = np.zeros_like(t)
    for t0 in np.sort(rng.uniform(0.0, 0.18, rng.integers(5, 9))):
        dt = t - t0
        on = dt >= 0
        x[on] += rng.uniform(0.4, 1.0) * rng.standard_normal(on.sum()) * np.exp(-dt[on] / rng.uniform(0.004, 0.012))
    x = np.convolve(x, np.ones(3) / 3, mode="same")
    for t0 in rng.uniform(0.0, 0.12, 2):
        x += ping(t, t0, rng.uniform(2400, 4200), 0.06, 0.35)
    x += 0.25 * shaped_noise(len(t), rng, band(2500, 9000, 0.0)) * np.exp(-t / 0.08)
    return normalise(x, 0.9)


def chime(seed, f):
    """A crystal struck once: inharmonic bar modes, a slow shimmer."""
    rng = np.random.default_rng(seed)
    t = _t(1.6)
    x = ping(t, 0.0, f, 0.7) + 0.45 * ping(t, 0.09, f * 1.5, 0.5) + 0.2 * ping(t, 0.2, f * 2.1, 0.4)
    x *= 1 + 0.08 * np.sin(2 * np.pi * 5.5 * t + rng.uniform(0, 6))
    return normalise(x, 0.75)


def heart_thump(seed):
    """Lub-dub: two low beats falling in pitch, the second softer, a breath of noise under them."""
    rng = np.random.default_rng(seed)
    t = _t(1.0)
    x = np.zeros_like(t)
    for t0, a in ((0.0, 1.0), (0.27, 0.75)):
        dt = t - t0
        on = dt >= 0
        f = 62 * np.exp(-dt[on] / 0.18) + 34
        phase = 2 * np.pi * np.cumsum(f) / SR
        x[on] += a * np.sin(phase) * np.exp(-dt[on] / 0.11) * np.clip(dt[on] / 0.004, 0, 1)
    x += 0.08 * shaped_noise(len(t), rng, band(40, 300, -0.5)) * np.exp(-t / 0.4)
    return normalise(x, 0.95)


def shatter(seed):
    """The heart's shell bursting: a crash of noise, dozens of ice shards ringing, a deep boom under it."""
    rng = np.random.default_rng(seed)
    t = _t(2.8)
    x = 0.9 * shaped_noise(len(t), rng, band(900, 12000, 0.2)) * np.exp(-t / 0.35)
    for t0 in rng.uniform(0.0, 0.7, 34):
        x += ping(t, t0, rng.uniform(1500, 5200), rng.uniform(0.15, 0.5), rng.uniform(0.15, 0.45))
    boom = np.sin(2 * np.pi * (46 * np.exp(-t / 0.6) + 28) * t) * np.exp(-t / 0.7)
    x += 1.2 * boom
    return normalise(x, 0.95)


def rumble(seed, seconds=3.2):
    """Ground and ice heaving: low noise swelling and fading, cracks breaking through it."""
    rng = np.random.default_rng(seed)
    t = _t(seconds)
    env = np.clip(t / 0.9, 0, 1) * np.clip((seconds - t) / 1.2, 0, 1)
    x = shaped_noise(len(t), rng, band(25, 160, -0.8)) * env * 1.4
    for i, t0 in enumerate(rng.uniform(0.3, seconds - 0.8, 6)):
        crack = ice_crack(seed * 10 + i)
        n = min(len(crack), len(t) - int(t0 * SR))
        x[int(t0 * SR):int(t0 * SR) + n] += 0.35 * crack[:n]
    return normalise(x, 0.95)


SYNTH = {
    "ice_crack_1": lambda: ice_crack(1), "ice_crack_2": lambda: ice_crack(2), "ice_crack_3": lambda: ice_crack(3),
    "chime_1": lambda: chime(11, 1180), "chime_2": lambda: chime(12, 1490), "chime_3": lambda: chime(13, 1760),
    "heart_thump_1": lambda: heart_thump(21), "heart_thump_2": lambda: heart_thump(22),
    "shatter": lambda: shatter(31), "rumble": lambda: rumble(41),
}


# ------------------------------------------------------------------ events
def v(name, pitch=1.0, volume=1.0, weight=1):
    """A vanilla sound file, re-pitched."""
    e = {"name": "minecraft:" + name, "pitch": pitch, "volume": volume}
    if weight != 1:
        e["weight"] = weight
    return e


def ours(name, pitch=1.0, volume=1.0):
    return {"name": "frostescalation:beast/" + name, "pitch": pitch, "volume": volume}


def many(prefix, numbers, pitch=1.0, volume=1.0):
    return [v(f"{prefix}{n}", pitch, volume) for n in numbers]


CRACKS = [ours(f"ice_crack_{i}") for i in (1, 2, 3)]
CHIMES = [ours(f"chime_{i}") for i in (1, 2, 3)]

# event -> (subtitle en, subtitle ru, sounds)
EVENTS = {
    "lurker.ambient": ("Underice Lurker gurgles", "Подлёдник булькает",
                       many("mob/guardian/land_idle", range(1, 5), 0.55) + many("mob/drowned/water/idle", range(1, 5), 0.6, 0.7)),
    "lurker.hurt": ("Underice Lurker hurts", "Подлёдник ранен", many("mob/guardian/land_hit", range(1, 5), 0.6)),
    "lurker.death": ("Underice Lurker dies", "Подлёдник погибает", [v("mob/guardian/land_death", 0.55)]),
    "lurker.bite": ("Underice Lurker bites", "Подлёдник кусает", many("mob/ravager/bite", range(1, 4), 1.25, 0.9)),
    "lurker.step": ("Underice Lurker slithers", "Подлёдник ползёт", many("mob/guardian/flop", range(1, 5), 0.7, 0.4)),

    "nitrogen_slime.squish": ("Nitrogen Slime squishes", "Азотный слизень шлёпает",
                              many("mob/slime/big", range(1, 5), 1.2) + many("block/powder_snow/step", range(1, 5), 0.8, 0.6)),
    "nitrogen_slime.hurt": ("Nitrogen Slime hurts", "Азотный слизень ранен",
                            many("mob/slime/big", range(1, 5), 1.45) + many("block/amethyst/step", range(1, 5), 0.8, 0.6)),
    "nitrogen_slime.death": ("Nitrogen Slime dies", "Азотный слизень погибает",
                             many("random/glass", range(1, 4), 1.4, 0.8) + many("mob/slime/big", range(1, 5), 0.9)),
    "nitrogen_slime.freeze": ("Nitrogen Slime freezes", "Азотный слизень замораживает",
                              many("block/powder_snow/break", range(1, 8), 0.7) + CHIMES),

    "frost_spirit.ambient": ("Frost Spirit wails", "Морозный дух стонет",
                             many("mob/vex/idle", range(1, 5), 0.6) + many("mob/allay/idle_without_item", range(1, 5), 0.5, 0.6)),
    "frost_spirit.charge": ("Frost Spirit shrieks", "Морозный дух визжит", many("mob/vex/charge", range(1, 4), 0.6)),
    "frost_spirit.hurt": ("Frost Spirit hurts", "Морозный дух ранен", many("mob/vex/hurt", range(1, 3), 0.65)),
    "frost_spirit.death": ("Frost Spirit fades", "Морозный дух рассеивается",
                           many("mob/vex/death", range(1, 3), 0.6) + [ours("chime_1", 0.6), ours("chime_2", 0.6)]),

    "exile.ambient": ("Exile grunts", "Изгнанник хрюкает", many("mob/piglin/idle", range(1, 6), 0.82)),
    "exile.angry": ("Exile snarls", "Изгнанник рычит", many("mob/piglin/angry", range(1, 5), 0.82)),
    "exile.hurt": ("Exile hurts", "Изгнанник ранен", many("mob/piglin/hurt", range(1, 4), 0.82)),
    "exile.death": ("Exile dies", "Изгнанник погибает", many("mob/piglin/death", range(1, 5), 0.82)),

    "nitrogen_strider.ambient": ("Nitrogen Strider chirps", "Азотный бродяга стрекочет", many("mob/strider/idle", range(1, 7), 0.75)),
    "nitrogen_strider.hurt": ("Nitrogen Strider hurts", "Азотный бродяга ранен", many("mob/strider/hurt", range(1, 5), 0.75)),
    "nitrogen_strider.death": ("Nitrogen Strider dies", "Азотный бродяга погибает", many("mob/strider/death", range(1, 5), 0.75)),
    "nitrogen_strider.step": ("Footsteps", "Шаги",
                              many("mob/strider/step", range(1, 6), 0.8, 0.7) + many("block/powder_snow/step", range(1, 5), 1.1, 0.5)),

    "cryo_mite.ambient": ("Cryo Mite chitters", "Криоклещ стрекочет",
                          many("mob/silverfish/say", range(1, 5), 1.3) + many("block/amethyst/step", range(1, 5), 1.5, 0.4)),
    "cryo_mite.hurt": ("Cryo Mite hurts", "Криоклещ ранен",
                       many("mob/silverfish/hit", range(1, 4), 1.3) + many("block/amethyst_cluster/break", range(1, 5), 1.6, 0.5)),
    "cryo_mite.death": ("Cryo Mite dies", "Криоклещ погибает",
                        [v("mob/silverfish/kill", 1.3)] + many("block/amethyst_cluster/break", range(1, 5), 1.4, 0.7)),
    "cryo_mite.step": ("Footsteps", "Шаги", many("mob/silverfish/step", range(1, 5), 1.4, 0.6)),

    "chained_blaze.ambient": ("Chained Blaze smoulders", "Скованный ифрит тлеет",
                              many("mob/blaze/breathe", range(1, 5), 0.6, 0.6) + many("block/chain/step", range(1, 7), 0.6, 0.5)),
    "chained_blaze.ambient_free": ("Blaze breathes", "Ифрит дышит", many("mob/blaze/breathe", range(1, 5), 0.85)),
    "chained_blaze.hurt_ice": ("Ice cracks", "Трещит лёд", CRACKS + many("mob/blaze/hit", range(1, 5), 0.6, 0.5)),
    "chained_blaze.hurt": ("Blaze hurts", "Ифрит ранен", many("mob/blaze/hit", range(1, 5), 0.75)),
    "chained_blaze.death": ("Blaze dies", "Ифрит погибает", [v("mob/blaze/death", 0.7)]),
    "chained_blaze.break_free": ("Ice bursts", "Лёд разлетается",
                                 [ours("shatter", 1.3)] + many("random/explode", range(1, 5), 1.4, 0.5)),
    "chained_blaze.shoot": ("Blaze shoots", "Ифрит стреляет", [v("mob/ghast/fireball4", 1.1, 0.8)]),

    "old_keeper.ambient": ("Old Keeper hums", "Старый смотритель гудит", many("block/vault/ambient", range(1, 4), 0.8, 0.8)),
    "old_keeper.hurt": ("Old Keeper clanks", "Старый смотритель лязгает",
                        many("mob/irongolem/hit", range(1, 5), 1.35) + many("block/copper/break", range(1, 5), 0.9, 0.7)),
    "old_keeper.death": ("Old Keeper breaks down", "Старый смотритель ломается",
                         [v("mob/irongolem/death", 1.3)] + many("block/copper/break", range(1, 5), 0.7)),
    "old_keeper.step": ("Footsteps", "Шаги",
                        many("mob/irongolem/walk", range(1, 5), 1.4, 0.6) + many("block/copper/step", range(1, 7), 0.9, 0.5)),
    "old_keeper.shoot": ("Old Keeper fires", "Старый смотритель стреляет", [v("mob/breeze/shoot", 0.8)] + CRACKS),

    "winter_heart.ambient": ("Heart of Winter beats", "Сердце Зимы бьётся",
                             many("mob/warden/heartbeat_", range(1, 5), 0.6, 1.4) + [ours("heart_thump_1"), ours("heart_thump_2")]),
    "winter_heart.hurt": ("Heart of Winter cracks", "Сердце Зимы трескается",
                          CRACKS + many("block/amethyst/break", range(1, 5), 0.6, 0.8)),
    "winter_heart.death": ("Heart of Winter shatters", "Сердце Зимы раскалывается", [ours("shatter")]),
    "winter_heart.shoot": ("Heart of Winter resonates", "Сердце Зимы звенит",
                           many("block/amethyst/resonate", range(1, 5), 0.55, 1.2) + CHIMES),

    "heart_golem.ambient": ("Body of the Heart growls", "Тело Сердца рычит",
                            many("mob/ravager/idle", range(1, 9), 0.55) + many("mob/warden/ambient_", range(1, 6), 0.7, 0.6)),
    "heart_golem.hurt": ("Body of the Heart hurts", "Тело Сердца ранено",
                         many("mob/ravager/hurt", range(1, 5), 0.6) + CRACKS),
    "heart_golem.death": ("Body of the Heart collapses", "Тело Сердца рушится",
                          many("mob/ravager/death", range(1, 4), 0.5)),
    "heart_golem.collapse": ("Ice crumbles", "Осыпается лёд", [ours("rumble"), ours("shatter", 0.7)]),
    "heart_golem.step": ("Heavy footsteps", "Тяжёлые шаги", many("mob/ravager/step", range(1, 6), 0.6) + CRACKS),
    "heart_golem.slam": ("Body of the Heart slams", "Тело Сердца бьёт",
                         many("mob/warden/attack_impact_", range(1, 3), 0.7, 1.2) + many("random/explode", range(1, 5), 0.7, 0.8)),
    "heart_golem.rise": ("Ice heaves", "Вздымается лёд", [v("mob/warden/emerge", 0.85, 1.4)] + [ours("rumble")]),
    "heart_golem.roar": ("Body of the Heart roars", "Тело Сердца ревёт", many("mob/ravager/roar", range(1, 5), 0.5, 1.6)),
}


def merge_lang(path, entries):
    data = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    data.update(entries)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def main():
    force = "--force" in sys.argv
    ffmpeg = shutil.which("ffmpeg") or r"C:\ffmpeg\bin\ffmpeg.exe"
    out = os.path.join(ASSETS, "sounds", "beast")
    written = 0
    for name, make in SYNTH.items():
        path = os.path.join(out, name + ".ogg")
        if force or not os.path.exists(path):
            write_ogg(make(), path, ffmpeg)
            written += 1
    sounds_json = os.path.join(ASSETS, "sounds.json")
    current = json.load(open(sounds_json, encoding="utf-8")) if os.path.exists(sounds_json) else {}
    for key in [k for k in current if k.startswith("beast.")]:
        del current[key]
    for event, (_, _, sounds) in EVENTS.items():
        current["beast." + event] = {"subtitle": "subtitles.frostescalation.beast." + event, "sounds": sounds}
    with open(sounds_json, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(current, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    lang = os.path.join(ASSETS, "lang")
    merge_lang(os.path.join(lang, "en_us.json"), {"subtitles.frostescalation.beast." + e: en for e, (en, _, _) in EVENTS.items()})
    merge_lang(os.path.join(lang, "ru_ru.json"), {"subtitles.frostescalation.beast." + e: ru for e, (_, ru, _) in EVENTS.items()})
    print(f"{written} sounds synthesised, {len(EVENTS)} events in sounds.json")
    print(" ".join(EVENTS))


if __name__ == "__main__":
    main()
