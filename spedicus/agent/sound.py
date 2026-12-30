"""Decides what is heard in a video, and when. sound_worker.py makes the sounds."""
import collections

MUSIC = {"calm": "ocean space sky nature night ice desert", "curious": "body city plain", "upbeat": "", "tense": "fire"}
# What is heard quietly where a told story happens, and what at night. A place that is not here is quiet, and the last word of a new one counts: "snowy mountain".
AROUND = {"sea": "sea", "beach": "sea", "harbor": "sea", "island": "sea", "ship": "ship", "boat": "ship", "street": "street", "town": "street", "bus": "street", "car": "street", "train": "train", "market": "market",
          "restaurant": "market", "park": "nature", "garden": "nature", "farm": "nature", "forest": "nature", "village": "nature", "mountain": "wind", "snow": "wind", "desert": "wind", "roof": "wind", "castle": "wind", "cave": "cave", "campfire": "fire",
          "space": "space", "inside the body": "body"}
AT_NIGHT = {"nature": "night", "market": "night"}
SOFT = {"sea", "nature", "wind", "night", "forest night"}  # Grass, sand and snow: nobody's heels are heard there.
INDOORS = {"bedroom", "kitchen", "bathroom", "living room", "laundry room", "school", "office", "shop", "restaurant", "hospital", "hallway", "castle", "attic", "library", "house", "hut", "tower", "tower room"}
DEEDS = {"knocks": "knock", "knocks at the door": "knock", "opens the door": "door", "walks": "steps"}  # Better than what a cartoon has for them.
SHORTEST = 2.5  # Seconds of a scene that are worth music of their own.
EVERY = 1 / 1.15  # Seconds between two heartbeats, as scene_worker.py draws them.


def mood(scenes):
    """The music that fits what is shown."""
    places = collections.Counter(s["place"] if isinstance(s, dict) else "plain" for s in scenes)
    most = places.most_common(1)[0][0]
    return next(name for name, fits in MUSIC.items() if most in fits.split())


def cues(scenes, starts, end):
    """What happens when: ([[kind, from, lasts, number]], [[place, from, to]]). `starts` are the
    times at which the scenes begin. Not everything makes a sound; that would only be noise."""
    found, places = [], []
    for number, (scene, start, to) in enumerate(zip(scenes, starts, [*starts[1:], end])):
        place = scene["place"] if isinstance(scene, dict) else "plain"
        if places and places[-1][0] == place:
            places[-1][2] = to
        else:
            if number:
                found.append(["cut", start, 0, 0])
            places.append([place, start, to])
        if not isinstance(scene, dict):
            continue
        heart = pops = 0
        for thing in scene["art"]:
            comes, stop, motion = start + thing["from"], thing.get("stop"), thing["motion"]
            if motion in ("beat", "pop"):
                found.append(["pop", comes, 0, pops])
                pops += 1
            elif not any(kind == motion and since >= start for kind, since, *_ in found):
                found.append([motion, comes, 0, 0])
            if motion == "beat" and not heart:  # One heart is heard, however many there are.
                heart, last = 1, min(to, start + stop if stop else to)
                while comes + 0.45 < last:
                    found.append(["beat", comes, 0, 0])
                    comes += EVERY
            if stop:
                found.append(["stop", start + stop, 0, 0])
    return found, places


def around(shot):
    """What is heard where a shot of a told story happens, or nothing."""
    place = shot.get("place") or ""
    if place.split()[-1:] == ["forest"] and shot.get("night"):
        return "forest night"
    kind = AROUND.get(place) or next((AROUND[w] for w in reversed(place.split()) if w in AROUND), "")
    return AT_NIGHT.get(kind, kind) if shot.get("night") else kind


def story(shots, starts, end):
    """What the music of a told story has to know: {"scenes": [[mood, from, to]], "big": [seconds], "last": when the last picture begins}, or nothing if its shots have
    no "mood". A shot with "big": True is the big moment. If none has it, it is where the tension breaks for the last time."""
    moods = [s.get("mood") for s in shots]
    if not any(moods):
        return {}
    now = next(m for m in moods if m)
    moods = [now := m or now for m in moods]  # The last picture, which asks to subscribe, goes on with what was there.
    moods = [m if m in MUSIC or m == "sad" else "curious" for m in moods]
    big = [n for n, s in enumerate(shots) if s.get("big") and n] or [n for n in range(1, len(shots) - 1) if moods[n - 1] == "tense" != moods[n]][-1:]
    scenes = []
    for number, (mood, start, to) in enumerate(zip(moods, starts, [*starts[1:], end])):
        if scenes and number not in big and (scenes[-1][0] == mood or to - start < SHORTEST and (number + 1 == len(shots) or moods[number + 1] != mood)):
            scenes[-1][2] = to
        else:
            scenes.append([mood, start, to])
    return {"scenes": scenes, "big": [starts[n] for n in big], "last": starts[-1]}


def scenery(shots, starts, end):
    """[[what is heard, from, to]] for the places of a told story."""
    out = []
    for shot, start, to in zip(shots, starts, [*starts[1:], end]):
        kind = around(shot)
        if out and out[-1][0] == kind and out[-1][2] == start:
            out[-1][2] = to
        elif kind:
            out.append([kind, start, to])
    return out


def feet(shot):
    return "soft steps" if around(shot) in SOFT and shot.get("place") not in INDOORS else "steps"


def deed(shot):
    """What a told story has for what somebody or something does, where that is better than the sound of a cartoon."""
    kind = DEEDS.get(shot["thing_does"]) if shot["thing"] else DEEDS.get(shot["does"])
    return feet(shot) if kind == "steps" else kind


def walks(shot, start, end):
    """[(sound, seconds)] for who comes in at the beginning of a shot and who leaves at the end of it."""
    steps = lambda who: "many steps" if who == "both" else feet(shot)
    inside, long, out = shot.get("place") in INDOORS, end - start, []
    if who := shot.get("enters"):
        out += [("door", start + 0.05), (steps(who), start + 0.75)] if inside and long > 2.2 else [(steps(who), start + 0.1)]
    if who := shot.get("leaves"):
        out += [(steps(who), max(start + 0.1, end - 2.2)), ("door", end - 0.9)] if inside and long > 2.2 else [(steps(who), max(start + 0.1, end - 1.3))]
    return out
