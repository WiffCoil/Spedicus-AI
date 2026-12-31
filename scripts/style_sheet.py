"""See art styles of one's own on one contact sheet, over the drawn stage, without a story or a model.

    python scripts/style_sheet.py designs.json sheet.jpg
    python scripts/style_sheet.py designs.json sheet.jpg --look
    python scripts/style_sheet.py designs.json sheet.jpg --like neon paper --scenes kitchen night

designs.json has one design, or a list of them, or {"name": design}. An entry of own-styles.json has its design in it and works too.
Each style gets the same scenes side by side. The order is told in the terminal. --look says what the critic (critic.py) sees in
each of them. --like adds styles that Spedicus has anyway, to compare. It needs FFmpeg and the small browser of the cartoon stage,
which is looked for in Spedicus's own folder and in Playwright's.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.look_at_style import browser  # noqa: E402
from spedicus.agent import critic, styles  # noqa: E402

SHOT = {"who": "you", "does": "waves", "feels": "happy", "thing": "", "thing_does": "sits", "size": "big", "camera": "still", "when": "", "shout": "", "speaker": "narrator", "also": "", "with": "friend", "with_feels": "happy",
        "with_does": "stands", "enters": "", "leaves": "", "cut": "fade", "caption": "", "alive": False, "place": "kitchen", "night": False, "mood": "calm"}
SCENES = {"kitchen": {}, "forest": {"place": "forest", "who": "mom", "with": "", "feels": "surprised"}, "night": {"place": "street", "night": True, "who": "worker", "with": "grandma", "with_feels": "sad"},
          "school": {"place": "school", "who": "teacher", "with": "", "does": "points"}, "beach": {"place": "beach", "who": "kid", "with": "grandpa", "feels": "sad"}, "room": {"place": "bedroom", "night": True, "who": "queen", "with": "", "does": "stands", "feels": "angry"}}


def stage(browser_file, ffmpeg):
    """What draws and measures: a function like Cartoon.stage(job, folder)."""
    def work(job, out):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder) / "chrome-headless-shell-x"
            name = "chrome-headless-shell" + browser_file.suffix
            try:
                home.mkdir()
                (home / name).symlink_to(browser_file)
            except OSError:  # Windows does not let everybody make links.
                shutil.rmtree(home)
                shutil.copytree(browser_file.parent, home)
            file = Path(folder) / "job.json"
            file.write_text(json.dumps(job), encoding="utf-8")
            done = subprocess.run([sys.executable, "-X", "utf8", styles.STAGE.with_name("stage_worker.py"), folder, file, ffmpeg, out], capture_output=True, text=True, encoding="utf-8", errors="replace")
            if done.returncode:
                raise SystemExit(done.stderr[-1500:])
    return work


def draw(work, looks, scenes, out, own=None, after=()):
    """Draw every look in every scene, "" is the usual one. after: also the picture this many frames later. Returns {look: [paths]}, the later ones behind the others."""
    shots = [{**SHOT, **SCENES[scene], "look": look} for look in looks for scene in scenes]
    ats = [n * 60 + 30 + more for n in range(len(shots)) for more in (0, *after)]
    out.mkdir(parents=True, exist_ok=True)
    work({"book": {}, "shots": shots, "timeline": [{"start": n * 2, "end": n * 2 + 2, "words": [["hello", n * 2 + .1, n * 2 + 1.5]]} for n in range(len(shots))], "rate": 30, "stills": ats, "own": own or {}}, out)
    return {look: [out / f"still-{(n * len(scenes) + k) * 60 + 30 + more}.jpg" for more in (0, *after) for k in range(len(scenes))] for n, look in enumerate(looks)}


def designs(given):
    """{id: (title, design)} from whatever is in the file."""
    if isinstance(given, dict):
        given = [given] if "design" in given or "mark" in given else [{"title": name, **({"design": d} if "design" not in d else d)} for name, d in given.items()]
    return {f"own-{n}": (d.get("title") or f"design {n}", d.get("design", d)) for n, d in enumerate(given, 1)}


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("designs", type=Path)
    ask.add_argument("sheet", type=Path)
    ask.add_argument("--like", nargs="*", default=[], help="ids of styles from stage/styles.json, or plain for no style")
    ask.add_argument("--scenes", nargs="*", default=["kitchen", "forest", "night"], choices=SCENES)
    ask.add_argument("--look", action="store_true", help="also tell what the critic sees")
    ask.add_argument("--across", type=int, default=3, help="how many styles stand beside each other")
    ask.add_argument("--browser")
    ask.add_argument("--ffmpeg", default=shutil.which("ffmpeg"))
    told = ask.parse_args()
    if not told.ffmpeg:
        raise SystemExit("FFmpeg is missing. Name it with --ffmpeg.")
    known = {s["id"] for s in styles.ALL if "font" in s} | {"plain"}
    if unknown := set(told.like) - known:
        raise SystemExit(f"These styles cannot be painted over the drawn stage: {', '.join(sorted(unknown))}. There are: {', '.join(sorted(known))}")
    own = designs(json.loads(told.designs.read_text(encoding="utf-8")))
    work, names = stage(browser(told.browser).resolve(), told.ffmpeg), {**{i: title for i, (title, _) in own.items()}, **{i: i for i in told.like}}
    with tempfile.TemporaryDirectory() as folder:
        folder, looks = Path(folder), ["" if i == "plain" else i for i in names]
        made = {}
        for n in range(0, len(looks), 6):  # A few at a time, so that one broken design does not cost all of them.
            made |= draw(work, looks[n:n + 6], told.scenes, folder / str(n), {i: d for i, (_, d) in own.items()})
        across, wide = min(told.across, len(looks)), len(told.scenes)
        rows = -(-len(looks) // across)
        cells = [made[looks[r * across + a]][k] if r * across + a < len(looks) else None for r in range(rows) for a in range(across) for k in range(wide)]
        blank = subprocess.run([told.ffmpeg, "-v", "error", "-f", "lavfi", "-i", "color=white:s=1080x1920", "-frames:v", "1", "-f", "image2pipe", "-c:v", "mjpeg", "-"], capture_output=True, check=True).stdout
        subprocess.run([told.ffmpeg, "-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", "-i", "-", "-vf", f"scale=240:-1,tile={across * wide}x{rows}:padding=4:color=white", "-frames:v", "1", "-update", "1", str(told.sheet)],
                       input=b"".join(c.read_bytes() if c else blank for c in cells), check=True)
        titles = list(names.values())
        for r in range(rows):
            print(f"row {r + 1}: " + " | ".join(titles[r * across:(r + 1) * across]))
        if told.look:
            plain = made.get("") or draw(work, [""], told.scenes, folder / "plain")[""]
            for look, title in zip(looks, titles):
                if look:
                    seen = critic.look({"styled": made[look], "plain": plain}, stage=work)
                    print(f"\n{title}: legible {seen['legible']:.2f}, color {seen['color']:.2f}, calm {seen['calm']:.2f}, like {', '.join(f'{i} {v:.2f}' for i, v in seen['like'][:3])}")
                    print("\n".join(f"  {fault}" for fault in seen["faults"]) or "  no faults")


if __name__ == "__main__":
    main()
