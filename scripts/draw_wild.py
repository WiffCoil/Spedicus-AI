"""Paint the animals of stage/wild.js, stage/wild_more.js and stage/wild_rare.js and the things of stage/wild_things.js into stage/real, and say where their eyes are in stage/wild_eyes.json.

python scripts/draw_wild.py [name ...] [--to FOLDER]    Node with Playwright and Pillow are needed, and only here. Without names it paints all of them.
"""
import argparse
import base64
import io
import json
import subprocess
from pathlib import Path

from PIL import Image

STAGE = Path(__file__).resolve().parent.parent / "spedicus/agent/stage"
DRAW = """
const {chromium} = require('playwright'), fs = require('fs');
(async () => { const b = await chromium.launch(), p = await b.newPage(); await p.addScriptTag({content: ['wild.js', 'wild_more.js', 'wild_rare.js', 'wild_things.js'].map(f => fs.readFileSync(process.argv[1] + '/' + f, 'utf8')).join('\\n') + ';window.WILD = WILD'});
  const made = await p.evaluate(only => Object.fromEntries((only.length ? only : [...WILD.names, ...Object.keys(WILD.things)]).map(n => { const k = 1.25, c = document.createElement('canvas'); c.width = 900 * k; c.height = 1000 * k; const g = c.getContext('2d'); g.scale(k, k); g.translate(120, 120);
    const eyes = WILD.draw(g, n); return [n, {eyes: eyes.map(([x, y, r]) => [(x + 120) * k, (y + 120) * k, r * k]), art: c.toDataURL().split(',')[1]}]; })), process.argv.slice(2));
  process.stdout.write(JSON.stringify(made)); await b.close(); })();
"""


def main():
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("names", nargs="*")
    ask.add_argument("--to", type=Path, default=STAGE / "real")
    told = ask.parse_args()
    done = subprocess.run(["node", "-e", DRAW, str(STAGE), *told.names], capture_output=True, text=True, encoding="utf-8", timeout=300)
    if done.returncode:
        raise SystemExit(done.stderr[-1500:])
    notes = told.to / "wild_eyes.json" if told.to != STAGE / "real" else STAGE / "wild_eyes.json"
    eyes = json.loads(notes.read_text(encoding="utf-8")) if notes.is_file() else {}
    for name, one in json.loads(done.stdout).items():
        picture = Image.open(io.BytesIO(base64.b64decode(one["art"]))).convert("RGBA")
        left, top, right, bottom = picture.getchannel("A").point(lambda a: 255 if a > 127 else 0).getbbox()  # A glow is cut off: eyes are counted from the edge of the body.
        picture, small = picture.crop((left, top, right, bottom)), 660 / max(right - left, bottom - top)
        wide, high = right - left, bottom - top
        picture.resize((round(wide * small), round(high * small)), Image.LANCZOS).save(told.to / f"{name}.webp", quality=88, method=6)
        if one["eyes"]:
            eyes[name.replace("_", " ")] = [[round((x - left) / wide, 3), round((y - top) / high, 3), round(r / wide, 3)] for x, y, r in one["eyes"][:2]]  # A spider has more, and two of them live.
    notes.write_text("{\n" + ",\n".join(f" {json.dumps(n)}: {json.dumps(eyes[n])}" for n in sorted(eyes)) + "\n}\n", encoding="utf-8")
    print(f"{len(json.loads(done.stdout))} pictures are in {told.to}")


if __name__ == "__main__":
    main()
