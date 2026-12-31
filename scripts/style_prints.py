"""Make stage/prints.json anew: how the painted styles look, in numbers, so that Spedicus can tell when a style of his own is only a copy.

    python scripts/style_prints.py

Run it after a style in stage/paints.js was changed or a new one was added, or after fingerprint() in critic.py was changed. It takes
some minutes without a graphics card. --pictures keeps the pictures, and uses those that are already there. It needs FFmpeg and the
small browser of the cartoon stage, which is looked for in Spedicus's own folder and in Playwright's.
"""
import argparse
import json
import math
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.look_at_style import browser  # noqa: E402
from scripts.style_sheet import SCENES, draw, stage  # noqa: E402
from spedicus.agent import critic, styles  # noqa: E402


def prints(measured):
    """{style: numbers of its pictures} -> the content of prints.json. A number that is another one in each scene says little about a style, so it counts less."""
    single = {style: [critic.fingerprint([p]) for p in pictures] for style, pictures in measured.items()}
    together = {style: critic.fingerprint(pictures) for style, pictures in measured.items()}
    spread = [math.sqrt(sum((row[k] - together[style][k]) ** 2 for style, rows in single.items() for row in rows) / sum(map(len, single.values()))) for k in range(len(next(iter(together.values()))))]
    return {"spread": [round(max(.05, s), 3) for s in spread], "styles": together}


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--pictures", type=Path)
    ask.add_argument("--browser")
    ask.add_argument("--ffmpeg", default=shutil.which("ffmpeg"))
    told = ask.parse_args()
    work, measured = stage(browser(told.browser).resolve(), told.ffmpeg or "ffmpeg"), {}
    with tempfile.TemporaryDirectory() as folder:
        for style in (s["id"] for s in styles.ALL if "font" in s):
            where = (told.pictures or Path(folder)) / style
            made = [where / f"still-{n * 60 + 30}.jpg" for n in range(len(SCENES))]
            if not all(p.with_suffix(".json").is_file() for p in made):
                made = draw(work, [style], list(SCENES), where)[style]
            measured[style] = critic.measure({"styled": made}, work)["pictures"]
            print(style)
    lines = prints(measured)
    critic.PRINTS.write_text('{"spread": ' + json.dumps(lines["spread"]) + ',\n "styles": {\n' + ",\n".join(f"  {json.dumps(i)}: {json.dumps(v)}" for i, v in lines["styles"].items()) + "}}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
