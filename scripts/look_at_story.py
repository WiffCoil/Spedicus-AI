"""See a whole storyboard on one picture, without a voice, a model or a film.

    python scripts/look_at_story.py story.json sheet.jpg
    python scripts/look_at_story.py story.json sheet.jpg --mend
    python scripts/look_at_story.py story.json sheet.jpg --moment 0.3 --browser /path/to/chrome-headless-shell

The story is {"lines": [{"say", "who"}], "shots": [{"place", "who", ...}]}, as cartoon.py directs it. "cast" ({name: {"alive": true}}) and "people"
(who is there besides those of stage/people.js: {name: look}) may be left out. One still for each line, with the line written under it. With --mend
the script supervisor (continuity.py) goes over it first, and says what it changed. It needs FFmpeg and the small browser of the cartoon stage,
which is looked for in the same places as by look_at_style.py.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.look_at_style import browser  # noqa: E402
from spedicus.agent import cartoon, folk, stage_worker, styles  # noqa: E402

LONG, RATE, WIDE, UNDER = 3.0, 30, 270, 96  # Seconds for each line, pictures in a second, how wide a still is, and the room for the words under it.
SHOT = {"place": "park", "night": False, "who": "you", "does": "stands", "feels": "calm", "thing": "", "also": "", "thing_does": "sits", "thing_feels": "calm", "size": "big",
        "camera": "push in", "when": "", "shout": "", "alive": False, "speaker": "narrator"}

# What stands in for a thing that nobody has drawn yet.
ANIMAL = ["body: oval, grey, big wide", "head: oval, light grey, medium round, on body at top left", "ears: triangle, dark grey, small tall, on head at both top corners, behind", "tail: oval, dark grey, medium long, on body at right, behind",
          "feet: oval, dark grey, small round, on body at both bottom corners"]
BOX = ["box: box, grey, big round", "stripe: box, light grey, same long, on box at middle"]


def things(shots, cast):
    """What the book of the film has to hold: the drawings of everything that is seen. The stage leaves out what has none, so a stand-in is there."""
    known, book = cartoon.Sketchbook(tempfile.gettempdir()), {}
    for name in dict.fromkeys(n for n in (*(s.get(k) for s in shots for k in ("thing", "also")), *((s.get("crowd") or {}).get(k) for s in shots for k in ("thing", "lead")), *cast) if n):
        drawn = known.find(name)
        if not drawn:
            alive = isinstance(cast, dict) and isinstance(cast.get(name), dict) and cast[name].get("alive")
            print(f"There is no drawing of the {name}. A grey {'animal' if alive else 'box'} stands in for it.")
        book[name] = drawn or cartoon.build(ANIMAL if alive else BOX)
    return book


def stills(shots, lines, moment, book, people, ffmpeg, given=None):
    """One picture of each shot, as bytes."""
    timeline = [{"start": n * LONG, "end": (n + 1) * LONG, "words": [[w, n * LONG + .1 + k * .25, n * LONG + .3 + k * .25] for k, w in enumerate(line["say"].split())]} for n, line in enumerate(lines)]
    at = [round((n + moment) * LONG * RATE) for n in range(len(shots))]
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder / "addon/chrome-headless-shell-x").mkdir(parents=True)
        real = browser(given).resolve()
        try:
            (folder / "addon/chrome-headless-shell-x" / ("chrome-headless-shell" + real.suffix)).symlink_to(real)
        except OSError:  # Windows does not let everybody make links.
            shutil.rmtree(folder / "addon/chrome-headless-shell-x")
            shutil.copytree(real.parent, folder / "addon/chrome-headless-shell-x")
        (folder / "job.json").write_text(json.dumps({"book": book, "shots": shots, "timeline": timeline, "rate": RATE, "stills": at, "people": people}), encoding="utf-8")
        stage_worker.main(folder / "addon", folder / "job.json", ffmpeg, folder)
        return [(folder / f"still-{n}.jpg").read_bytes() for n in at]


def sheet(pictures, words, out, ffmpeg, across=6):
    """The stills beside each other, and under each what is said there."""
    across, high = min(across, len(pictures)), WIDE * 16 // 9
    rows = -(-len(pictures) // across)
    told = []
    for n, text in enumerate(words):
        text = "\\N".join(textwrap.wrap(text.replace("{", "(").replace("}", ")"), 34)[:7])
        told.append(f"Dialogue: 0,0:00:00.00,0:00:10.00,S,,0,0,0,,{{\\pos({n % across * WIDE + 8},{n // across * (high + UNDER) + high + 6})}}{text}")
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder / "words.ass").write_text(f"[Script Info]\nPlayResX: {across * WIDE}\nPlayResY: {rows * (high + UNDER)}\nWrapStyle: 2\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, "
                                          "BorderStyle, Outline, Shadow, Alignment\nStyle: S,Fredoka One,17,&H00201820,1,0,0,7\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, "
                                          "MarginV, Effect, Text\n" + "\n".join(told) + "\n", encoding="utf-8")
        shutil.copy(styles.FONTS / "FredokaOne.ttf", folder)
        subprocess.run([ffmpeg, "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-i", "-", "-vf", f"scale={WIDE}:{high},pad={WIDE}:{high + UNDER}:0:0:white,tile={across}x{rows}:color=white,"
                        "ass=words.ass:fontsdir=.", "-frames:v", "1", "-update", "1", "-q:v", "3", str(Path(out).resolve())], input=b"".join(pictures), cwd=folder, check=True)


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("story", type=Path)
    ask.add_argument("picture", type=Path)
    ask.add_argument("--mend", action="store_true", help="let continuity.py go over it first")
    ask.add_argument("--moment", type=float, default=.7, help="which moment of each line is shown, from 0 to 1")
    ask.add_argument("--across", type=int, default=6)
    ask.add_argument("--browser")
    ask.add_argument("--ffmpeg", default=shutil.which("ffmpeg"))
    told = ask.parse_args()
    if not told.ffmpeg:
        raise SystemExit("FFmpeg is missing. Name it with --ffmpeg.")
    story = json.loads(told.story.read_text(encoding="utf-8"))
    lines, shots, cast, people = story["lines"], story["shots"], story.get("cast") or {}, story.get("people") or {}
    if not shots or len(lines) != len(shots):
        raise SystemExit(f"Every line needs one shot. There are {len(lines)} lines and {len(shots)} shots.")
    if told.mend:
        from spedicus.agent import continuity
        shots, notes = continuity.mend(lines, shots, cast, [*folk.ready(), *people])
        print("\n".join(notes) or "Nothing had to be changed.")
    shots = [{**SHOT, **shot} for shot in shots]
    pictures = stills(shots, lines, min(.99, max(0, told.moment)), things(shots, cast), people if isinstance(people, dict) else {}, told.ffmpeg, told.browser)
    words = [f"{n}. " + (f"{line['who'].upper()}: " if line.get("who", "narrator") != "narrator" else "") + line["say"] for n, line in enumerate(lines, 1)]
    sheet(pictures, words, told.picture, told.ffmpeg, max(1, told.across))


if __name__ == "__main__":
    main()
