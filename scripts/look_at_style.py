"""See a whole art style on one picture, without a story, a model or a graphics card.

    python scripts/look_at_style.py neon neon.jpg
    python scripts/look_at_style.py neon neon.jpg --deeds
    python scripts/look_at_style.py neon neon.jpg --browser /path/to/chrome-headless-shell

One row for each scene, three moments of it from left to right. With --deeds, a row for each thing that can happen: it cracks open,
rolls, goes dark. The rows are named in the terminal. It needs FFmpeg and the small browser of the cartoon stage. The browser is
looked for in Spedicus's own folder and in Playwright's.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from spedicus.agent import places, realistic, schemes, stage_worker, styles  # noqa: E402

LONG, RATE, MOMENTS = 3.0, 30, (.5, 1.4, 2.7)
SHOT = {"place": "kitchen", "night": False, "who": "nobody", "does": "points", "feels": "happy", "thing": "egg", "also": "nest", "thing_does": "sits", "thing_feels": "calm",
        "size": "big", "camera": "still", "when": "", "shout": "", "alive": False, "speaker": "narrator", "near": False, "label": "", "wears": [], "scene": "", "marks": []}
MARKS = ["warm egg", "thin shell", "nest", "chick"]
DEEDS = (("cracks open", "egg", "nest"), ("rolls", "egg", ""), ("slides", "refrigerator", ""), ("freezes", "bread", ""), ("heats up", "cooking", ""), ("goes dark", "electric light bulb", ""), ("is built", "nest", ""),
         ("goes in", "bread", "basket"), ("comes out", "egg", "nest"))


def browser(given):
    """A folder that looks like the add-on of the stage: chrome-headless-shell-x/chrome-headless-shell."""
    home = Path.home()
    places = [Path(given)] if given else [p for top in (home / ".spedicus", Path("/opt/pw-browsers"), home / ".cache/ms-playwright", home / "AppData/Local/ms-playwright",
                                                       home / "Library/Caches/ms-playwright") if top.is_dir() for p in sorted(top.rglob("chrome-headless-shell*"), reverse=True)]
    found = next((p for p in places if p.is_file() and p.suffix in ("", ".exe")), None)
    if not found:
        raise SystemExit("There is no chrome-headless-shell. Make one cartoon with Spedicus, or run: npx playwright install chromium-headless-shell. Then name it with --browser.")
    return found


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("style", help="its id in stage/styles.json, such as neon")
    ask.add_argument("picture", type=Path)
    ask.add_argument("--deeds", action="store_true")
    ask.add_argument("--who", default="mom", help="who is in the scenes that have somebody, or nobody")
    ask.add_argument("--place", default="kitchen", help="where it takes place, such as forest, or none for no place at all")
    ask.add_argument("--seed", type=int, default=3, help="another number builds the place anew")
    ask.add_argument("--thing", default="egg")
    ask.add_argument("--also", default="nest", help="the second thing, or nothing")
    ask.add_argument("--down", action="store_true", help="the thing is an animal that fell over")
    ask.add_argument("--only", default="", help="the names of a few scenes with commas, to see those larger")
    ask.add_argument("--browser")
    ask.add_argument("--ffmpeg", default=shutil.which("ffmpeg"))
    told = ask.parse_args()
    style = next((s for s in styles.ALL if s["id"] == told.style), None)
    if not style or not styles.has_scheme(style):
        raise SystemExit(f"{told.style} has no scheme_{told.style}.js yet. There are: {', '.join(schemes.ALL)}")
    if not told.ffmpeg:
        raise SystemExit("FFmpeg is missing. Name it with --ffmpeg.")
    scenes = schemes.ALL[told.style]["scenes"]
    if told.deeds:
        scene = next(n for n, s in scenes.items() if s.get("acts") and not s["needs"]) if any(s.get("acts") and not s["needs"] for s in scenes.values()) else next(iter(scenes))
        rows = [(f"{thing} {deed}", {"scene": scene, "thing": thing, "also": also, "thing_does": deed}) for deed, thing, also in DEEDS]
    else:
        rows = [(name, {"scene": name, "who": told.who, "marks": MARKS[:s["marks"]] if s["needs"] != "number" else ["40"], "shout": "40" if s["needs"] == "number" else ""})
                for name, s in scenes.items() if not told.only or name in told.only.split(",")]
        if not told.only or "end" in told.only.split(","):
            rows.append(("end", {"end": "See you soon!"}))
    shots = [{**SHOT, "place": told.place, "thing": told.thing, "also": told.also.replace("nothing", ""), **own} for _, own in rows]
    for shot in shots:
        shot["scales"] = schemes.scales(shot["thing"], shot["also"]) if scenes.get(shot.get("scene"), {}).get("both") else {}
        if told.down:
            shot["down"] = {shot["thing"]: ["lies", ""]}
    drawn = {name: realistic.art(file) for shot in shots for name in (shot["thing"], shot["also"]) if name and (file := realistic.find(name, loose=False))}  # As the films have them.
    sets = {told.place: places.plan(told.place, told.seed, None, (), ())} if told.place in places.PLACES else {}
    drawn |= {name: realistic.art(file) for name in places.pictures(sets) if name not in drawn and (file := realistic.find(name, loose=False))}
    timeline = [{"start": n * LONG, "end": (n + 1) * LONG, "words": [[w, n * LONG + 1 + k * .3, n * LONG + 1.25 + k * .3] for k, w in enumerate(name.split())]} for n, (name, _) in enumerate(rows)]
    at = [round((n * LONG + m) * RATE) for n in range(len(rows)) for m in MOMENTS]
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder / "addon/chrome-headless-shell-x").mkdir(parents=True)
        real = browser(told.browser).resolve()
        name = "chrome-headless-shell" + real.suffix
        try:
            (folder / "addon/chrome-headless-shell-x" / name).symlink_to(real)
        except OSError:  # Windows does not let everybody make links.
            shutil.rmtree(folder / "addon/chrome-headless-shell-x")
            shutil.copytree(real.parent, folder / "addon/chrome-headless-shell-x")
        (folder / "job.json").write_text(json.dumps({"book": drawn, "shots": shots, "timeline": timeline, "rate": RATE, "solid": True, "people": {}, "sets": sets, "puppets": {},
                                                     "stills": at, "style": styles.job(style)}), encoding="utf-8")
        stage_worker.main(folder / "addon", folder / "job.json", told.ffmpeg, folder)
        half = -(-len(rows) // 2)  # Two scenes beside each other, or the sheet gets too long.
        order = [n * 3 + k for r in range(half) for n in (r, r + half) for k in range(3)]
        pictures = [(folder / f"still-{at[n]}.jpg").read_bytes() if n < len(at) else (folder / f"still-{at[0]}.jpg").read_bytes() for n in order]
        subprocess.run([told.ffmpeg, "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-i", "-", "-vf", f"scale={320 if told.only else 200}:-1,tile=6x{half}", "-frames:v", "1", "-update", "1",
                        str(told.picture)], input=b"".join(pictures), check=True)
    for r in range(half):
        print(f"row {r + 1}: {rows[r][0]}" + (f" | {rows[r + half][0]}" if r + half < len(rows) else ""))


if __name__ == "__main__":
    main()
