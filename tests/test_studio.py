import html
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from spedicus.agent import live, stage_worker

STAGE = stage_worker.STAGE
FIELDS = {"surface": "plain paper canvas linen wood parchment stone metal board night", "mark": "flat wash strokes hatch dots tiles threads scales spray scraps rings bricks",
          "line": "none ink chalk cut seam double glow gold", "light": "flat steps soft relief glow halo"}
PLAIN = {"surface": "paper", "ground": "#f1e7d0", "palette": ["#1b1230", "#5a2a62", "#c24d5a", "#f0a04b", "#ffe9b0"], "hold_to": .7, "mark": "flat", "size": .4, "turn": .3, "line": "ink", "line_color": "#1b1230",
         "weight": .4, "light": "soft", "depth": .5, "form": "true", "bend": 0, "motion": "smooth", "change": "cut", "border": "none", "wear": 0}
# The browser that draws the films, if this computer has one: SPEDICUS_BROWSER says where.
BROWSER = os.environ.get("SPEDICUS_BROWSER") or shutil.which("chrome-headless-shell")


def words(field):
    return FIELDS[field].split()


class StudioTests(unittest.TestCase):
    text = (STAGE / "studio.js").read_text(encoding="utf-8")

    def part(self, name):
        """What a list such as SURFACE holds: {word: the lines about it}."""
        body = re.search(rf"^  const {name} = \{{\n(.*?)^  \}}", self.text, re.S | re.M)[1]
        found = re.split(r"^    (\w+): ", body, flags=re.M)[1:]
        return dict(zip(found[::2], found[1::2]))

    def test_every_word_of_a_design_can_be_painted(self):
        for field in FIELDS:
            self.assertEqual(list(self.part(field.upper())), words(field))

    def test_every_piece_is_whole_and_uses_no_reserved_name(self):
        for field in FIELDS:
            for word, text in self.part(field.upper()).items():
                for a, b in ("()", "[]", "{}"):
                    self.assertEqual(text.count(a), text.count(b), f"{field} {word}")
                self.assertNotRegex(text, r"\bgl_|\w__\w|\b(?:flat|half|sample|input|output|filter|common) =", f"{field} {word}")  # GLSL keeps these names for itself.
                self.assertNotIn("${", text)  # They know a design only by the numbers in help().

    def test_what_stands_in_a_design_is_never_a_program(self):
        """Only numbers, colors that were read as numbers, and words that are in the lists reach the GLSL."""
        self.assertNotRegex(self.text, r"\beval\b|Function\(|innerHTML")
        for name in ("help", "paint"):
            body = re.search(rf"^  const {name} = .*?`;$", self.text, re.S | re.M)[0]
            for said in re.findall(r"\$\{((?:[^{}`]|`[^`]*`)+)\}", body):
                self.assertRegex(said, r"^(?:num|vec)\(|^q\.(?:length|map\(vec\))|^lum\(d\.ground\) > |^[A-Z]+\[|^d\.(?:surface == 'night'|wear > )", said)
        self.assertIn("Object.hasOwn(list, v) ? v : or", self.text)

    def test_both_stages_and_the_player_know_his_own_styles_before_they_paint(self):
        page, player = (STAGE / "index.html").read_text(encoding="utf-8"), (STAGE / "live.js").read_text(encoding="utf-8")
        for names in re.findall(r"\[('people',[^\]]*)", page):
            order = names.replace("'", "").split(",")
            self.assertLess(order.index("paints"), order.index("studio"))
            self.assertLess(order.index("studio"), order.index("looks" if "looks" in order else "brush"))
        self.assertLess(page.index("STUDIO.take(job.own)"), page.index("await open_(job)"))
        self.assertLess(player.index("STUDIO.take(f.own)"), player.index("await open_("))
        self.assertIn("studio.js", stage_worker.FILES)

    def test_the_player_hears_of_his_own_styles(self):
        film = type("Film", (), {"drawn": {}, "crew_too": {}, "folk": None, "own_styles": lambda film, shots: {"own-3f9a1c": PLAIN}, "timeline": lambda *a: []})()
        reel = live.Reel(film)
        self.assertEqual(reel.view()["own"], {})
        reel.direct([], [], {})
        self.assertEqual(reel.view()["own"], {"own-3f9a1c": PLAIN})
        self.assertFalse(reel.broken)

    @unittest.skipUnless(BROWSER, "needs the browser of the stage")
    def test_whatever_is_in_a_design_it_can_be_painted(self):
        own = {f"own-{word}-{field}": {**PLAIN, field: word} for field in FIELDS for word in words(field)}
        for v in (0, 1):
            for n, mark in enumerate(words("mark")):
                own[f"own-{v}-{n}"] = {**PLAIN, "mark": mark, "surface": words("surface")[n % 10], "line": words("line")[n % 8], "light": words("light")[(n + v) % 6], **dict.fromkeys(("size", "turn", "weight", "depth", "wear", "hold_to"), v)}
        own |= {"own-none": None, "own-empty": {}, "own-list": [1], "own-black": {**PLAIN, "palette": ["#000000"] * 3, "ground": "#000000", "line_color": "#000000"},
                "own-wrong": {"surface": "constructor", "mark": "__proto__", "line": "toString", "light": 5, "size": "1);", "turn": None, "depth": -5, "wear": 9e99, "palette": ["red", "#12"], "ground": "x"}}
        files = "".join(f'<script src="{(STAGE / name).as_uri()}.js"></script>' for name in ("people", "form", "stage", "hair", "face", "body", "puppet", "rooms", "animals", "paints", "studio", "brush"))
        page = f"""<!doctype html><meta charset="utf-8"><body>{files}<pre id="said"></pre><script>const own={json.dumps(own)},wrong=[];cv.width=108;cv.height=192;try{{STUDIO.take({{...own,watercolor:{{}}}});brush.must=true;area(0,0,108,192,'#ccaa88');brush.behind();
for(const id in own)try{{brush.over(id,1,'x')}}catch(e){{wrong.push(id+' '+e)}}}}catch(e){{wrong.push(String(e))}}document.getElementById('said').textContent='@@'+JSON.stringify([Object.keys(PAINTS).filter(n=>n.startsWith('own-')).length,wrong,'help' in PAINTS.watercolor])+'@@'</script>"""
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            Path(folder, "page.html").write_text(page, encoding="utf-8")
            said = subprocess.run([BROWSER, "--no-sandbox", *stage_worker.NO_CARD, "--ignore-gpu-blocklist", "--allow-file-access-from-files", f"--user-data-dir={folder}/user", "--dump-dom", "--timeout=170000", Path(folder, "page.html").as_uri()],
                                  capture_output=True, text=True, encoding="utf-8", timeout=180).stdout
        self.assertEqual(json.loads(html.unescape(re.search(r"@@(\[.*\])@@", said, re.S)[1])), [len(own), [], False])


if __name__ == "__main__":
    unittest.main()
