"""Paint the animals of stage/animals.js again, after something in it was changed.

    python scripts/draw_animals.py
    python scripts/draw_animals.py --browser /path/to/chrome-headless-shell

It writes stage/real/cat.webp and the others, the same animals in other colors in stage/real/coats, and where their eyes are in stage/eyes.json.
It needs the small browser of the cartoon stage, which is looked for in the same places as by look_at_style.py.
"""
import argparse
import base64
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.look_at_style import browser  # noqa: E402
from spedicus.agent import realistic  # noqa: E402

PAINT = """const made={};for(const n of ANIMALS.names){const[w,h]=ANIMALS.size(n),e=ANIMALS.eyes(n);made[n]={size:[w,h],eyes:e,coats:{}};
for(const[i,k]of ANIMALS.coats(n).entries()){const q=document.createElement('canvas');q.width=w;q.height=h;ANIMALS.draw(q.getContext('2d'),n,k);made[n].coats[i?k:'']=q.toDataURL('image/webp',.88).split(',')[1]}}
document.body.textContent='MADE'+JSON.stringify(made)+'MADE'"""
CLOSER = .86  # The silent films move the second eye this much nearer to the first, see eyes() in stage/tale.js.
FULL = .94  # There every picture lies in the middle of a square, and its longer side takes this much of it, see cushion() in stage/solid.js.


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--browser")
    told = ask.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        page = Path(folder) / "page.html"
        page.write_text(f"<!doctype html><meta charset=utf-8><body><script>{(realistic.STAGE / 'animals.js').read_text(encoding='utf-8')}\n{PAINT}</script>", encoding="utf-8")
        seen = subprocess.run([str(browser(told.browser)), "--dump-dom", *(["--no-sandbox"] if sys.platform == "linux" else []), f"--user-data-dir={folder}/home", page.as_uri()], capture_output=True, text=True, timeout=120).stdout
    made = json.loads(re.search(r"MADE(\{.*\})MADE", seen, re.S)[1])
    file = realistic.STAGE / "eyes.json"
    eyes = json.loads(file.read_text(encoding="utf-8"))
    (realistic.READY / "coats").mkdir(exist_ok=True)
    for name, animal in made.items():
        for coat, picture in animal["coats"].items():
            (realistic.READY / (f"coats/{name}_{coat}.webp" if coat else f"{name}.webp")).write_bytes(base64.b64decode(picture))
        wide, high = (FULL * side / max(animal["size"]) for side in animal["size"])
        (x, y, r), (x2, y2, r2) = ((.5 + (x - .5) * wide, .5 + (y - .5) * high, r * wide) for x, y, r in animal["eyes"])
        eyes[name] = [[round(n, 3) for n in e] for e in ((x, y, r), (x + (x2 - x) / CLOSER, y2, r2))]
        print(f"{name}: {', '.join(c or 'as usual' for c in animal['coats'])}")
    file.write_text("{\n" + ",\n".join(f" {json.dumps(n)}: {json.dumps(eyes[n])}" for n in sorted(eyes)) + "\n}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
