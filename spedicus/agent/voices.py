"""Who speaks how in a story: a voice of their own for everybody in it, and for every line the way it is said.

The voices are Kokoro's, see shorts.VOICES. Nobody chooses them by hand: the same people always get the same voices.
"""
import re
import zlib

# From the ones that sound best to the ones that are only there for a big cast. The first few of a list are as good as each other.
WOMEN = "bella sarah aoede kore nova isabella alloy heart jessica river sky alice lily emma nicole".split()
MEN = "michael fenrir eric puck echo liam onyx george fable lewis daniel adam santa".split()
# Who is right for which age. The others of the same list come after them.
FIT = {("woman", "old"): "emma isabella alice", ("man", "old"): "george lewis daniel santa", ("woman", "teen"): "sky jessica nova river", ("man", "teen"): "liam puck echo",
       ("woman", "kid"): "sarah jessica sky lily", ("man", "kid"): "river alloy kore nova", ("man", "big"): "onyx fenrir adam", ("man", "small"): "puck liam echo"}
PITCH = {"kid": 1.22, "teen": 1.07, "adult": 1.0, "old": 0.95}  # As cartoon.VOICES and folk.voice have it.
SIZES = {"small": 0.07, "tiny": 0.12, "little": 0.07, "short": 0.03, "tall": -0.03, "big": -0.06, "large": -0.06, "huge": -0.1, "giant": -0.12}
# How a feeling is spoken: speed, loudness, and seconds of quiet before it. Then the mood of a scene, which is all that a narrator goes by.
FEELS = {"happy": (1.04, 1.05, 0), "scared": (1.10, 0.95, 0), "angry": (1.06, 1.18, 0), "sad": (0.88, 0.82, 0.22), "surprised": (1.07, 1.10, 0.05), "tired": (0.88, 0.80, 0.18), "disgusted": (0.96, 1.0, 0.08),
         "proud": (0.97, 1.08, 0.05), "embarrassed": (0.95, 0.82, 0.15), "calm": (0.95, 0.92, 0.05), "excited": (1.10, 1.12, 0)}
MOODS = {"calm": (0.96, 0.94, 0.05), "curious": (1.0, 1.0, 0), "upbeat": (1.03, 1.03, 0), "tense": (1.02, 0.95, 0.05), "sad": (0.92, 0.88, 0.15)}


def plain(voice):
    return re.sub(r"^[a-z]{2}_", "", str(voice).lower())


def cast(people, narrator, taken=()):
    """{name: (voice, pitch)}: everybody in a story and the voice that is theirs alone. people: [{"name", "age", "sex", "size"}], where an empty "sex" means that the story does not say.
    What comes out does not depend on their order. Whoever the story says most about chooses first, and a tie is broken by the name."""
    around, out, known = [plain(narrator), *taken], {}, {}  # taken: the voices of those who are known from an earlier part.
    for one in sorted(people, key=lambda p: [str(p.get(k) or "") for k in ("name", "age", "sex", "size")]):
        known.setdefault(one["name"], one)
    for name, one in sorted(known.items(), key=lambda p: (not p[1].get("sex"), p[1].get("age") in (None, "", "adult"), p[0])):
        age, size, sex = one.get("age") if one.get("age") in PITCH else "adult", str(one.get("size") or "").lower(), one.get("sex")
        luck = lambda what: zlib.crc32(f"{what} {name}".encode())
        if sex not in ("woman", "man"):  # Two who talk to each other are told apart best if one sounds like a man and one like a woman.
            women, men = (sum(v in side for v in around[1:]) for side in (WOMEN, MEN))
            sex = "woman" if women < men or women == men and luck("sex") % 2 else "man"
        choice = lambda list_: sorted(list_[:3], key=luck) + list_[3:]
        rest = WOMEN if sex == "woman" or age == "kid" else MEN  # A boy is spoken by a woman, as in every cartoon.
        first = FIT.get((sex, age)) or FIT.get((sex, "big" if SIZES.get(size, 0) < -0.05 else "small" if SIZES.get(size, 0) > 0.05 else ""), "")
        order = list(dict.fromkeys([*choice(first.split()), *choice([v for v in rest if v not in first.split()]), *WOMEN, *MEN]))
        high = PITCH[age] + SIZES.get(size, 0) - (0.06 if (sex, age) == ("man", "kid") else 0)
        voice = next((v for v in order if v not in around), None)
        if not voice:  # More people than voices. Somebody sounds like another one, but smaller or bigger.
            voice = min(order[:8], key=around.count)
            taken = [1.0] * (voice == around[0]) + [p for v, p in out.values() if v == voice]
            high = min((0.8 + 0.05 * n for n in range(13)), key=lambda p: (-min(0.1, *(abs(p - t) for t in taken)), abs(p - high)))
        around.append(voice)
        out[name] = (voice, round(min(1.4, max(0.8, high)), 2))
    return out


def way(line, shot, last=None):
    """How a line is spoken: {"speed", "gain", "before", "after"}, for the job of voice_worker.py. `last` is the line before it, for the breath that somebody takes before their turn."""
    who, mood = line.get("who", "narrator"), MOODS.get(shot.get("mood"), (1, 1, 0))
    feels = line.get("feels") or (shot.get("feels") if shot.get("who") == who else "")  # The face in the picture may be somebody else's.
    speed, gain, before = FEELS.get(feels, (1, 1, 0)) if who != "narrator" else mood
    if who != "narrator":  # The feeling counts, and the scene colours it a little.
        speed, gain, before = speed * (1 + (mood[0] - 1) / 3), gain * (1 + (mood[1] - 1) / 3), max(before, mood[2])
    said, after = line["say"].strip().rstrip("\"'\u201d\u2019)"), 0
    if last and last.get("who", "narrator") != who:  # shorts.GAP is already there, and whoever is startled answers at once.
        before = max(before, 0.04 if feels in ("scared", "excited", "angry", "surprised") else 0.14)
    if said.endswith("?"):
        after = 0.22
    elif said.endswith(("...", "\u2026")):
        speed, after = speed * 0.95, 0.3
    elif said.endswith("!"):
        gain *= 1.06
    if shot.get("big"):  # The picture changes and nothing is said yet.
        before = max(before, 0.35)
    return {"speed": round(min(1.2, max(0.8, speed)), 3), "gain": round(min(1.3, max(0.7, gain)), 3), "before": round(before, 2), "after": round(after, 2)}


def ways(lines, shots):
    """The way of every line, in the order of the film."""
    return [way(line, shot, last) for line, shot, last in zip(lines, shots, [None, *lines])]
