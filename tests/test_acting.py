import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from spedicus.agent import cartoon

STAGE = Path(cartoon.__file__).with_name("stage")
PARTS = ("people", "form", "stage", "hair", "face", "body", "puppet", "rooms", "animals", "paints", "studio", "brush", "play")
SHOT = {"place": "park", "night": False, "who": "mom", "does": "stands", "feels": "happy", "thing": "", "thing_does": "sits", "thing_feels": "calm", "size": "big", "camera": "push in", "when": "", "shout": "", "alive": False,
        "speaker": "narrator", "also": ""}
EMPTY = {"with": "", "with_does": "", "with_feels": "", "enters": "", "leaves": "", "cut": "", "caption": ""}
BALL = [{"kind": "oval", "x": 0, "y": -200, "w": 200, "h": 200, "color": "#e8432e"}]
# Draws the frames that are asked for, in that order, and gives a number for the pixels of each, or of a part of it.
DRAWS = """const {chromium}=require('playwright'),fs=require('fs');(async()=>{const job=JSON.parse(fs.readFileSync(process.argv[2])),b=await chromium.launch(),p=await b.newPage();await p.setContent('<body></body>');
for(const f of job.parts)await p.addScriptTag({content:fs.readFileSync(f,'utf8')});
console.log(JSON.stringify(await p.evaluate(async job=>{await puppets_({});await open_(job);return job.frames.map(([n,x,y,w,h])=>{try{frame(n,true)}catch(e){return 'ERROR '+n+' '+e.message}
const d=new Uint32Array(cv.getContext('2d').getImageData(x,y,w,h).data.buffer);let v=5381;for(let i=0;i<d.length;i++)v=(Math.imul(v,33)^d[i])|0;return v})},job)));await b.close()})().catch(e=>{console.error(e.message);process.exit(3)})"""
ALL = (0, 0, 1080, 1920)


def words(n, seconds=3.0):
    return [[f"word{i}", n * seconds + i * 0.4, n * seconds + i * 0.4 + 0.35] for i in range(6)]


class ActingTests(unittest.TestCase):
    def draw(self, shots, frames):
        """The numbers of these frames; a frame is (shot, second in it) and, if wanted, a part of the picture."""
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not here")
        paths = os.pathsep.join(filter(None, (os.environ.get("NODE_PATH"), str(Path(node).resolve().parents[1] / "lib/node_modules"))))
        shots = [{**SHOT, **s} for s in shots]
        job = {"parts": [str(STAGE / f"{p}.js") for p in PARTS], "book": {"ball": BALL}, "shots": shots, "rate": 30, "people": {}, "sets": {}, "style": None,
               "timeline": [{"start": n * 3.0, "end": n * 3.0 + 3.0, "words": words(n)} for n in range(len(shots))], "frames": [[round((f[0] * 3 + f[1]) * 30), *(f[2] if len(f) > 2 else ALL)] for f in frames]}
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "draw.js").write_text(DRAWS, encoding="utf-8")
            (Path(temp) / "job.json").write_text(json.dumps(job), encoding="utf-8")
            done = subprocess.run([node, str(Path(temp) / "draw.js"), str(Path(temp) / "job.json")], capture_output=True, text=True, timeout=300, env={**os.environ, "NODE_PATH": paths})
        if re.search(r"Cannot find module 'playwright'|Executable doesn't exist", done.stderr):
            self.skipTest("no browser is here")
        self.assertEqual(done.returncode, 0, done.stderr)
        made = json.loads(done.stdout)
        self.assertEqual([m for m in made if str(m).startswith("ERROR")], [])
        return made

    def test_a_shot_without_the_new_fields_is_the_same_as_with_empty_ones(self):
        shots = [{"does": d} for d in ("stands", "walks", "gives", "points")]
        times = [(n, t) for n in range(4) for t in (0.1, 1.2, 2.5)]
        self.assertEqual(self.draw(shots, times), self.draw([{**EMPTY, **s} for s in shots], times))

    def test_a_frame_is_the_same_in_any_order(self):
        two = {"with": "kid", "with_feels": "sad"}
        shots = [{**two, "speaker": "mom", "caption": "The next morning"}, {**two, "speaker": "kid", "camera": "close on with"}, {**two, "enters": "both", "cut": "fade", "place": "kitchen"}, {**two, "leaves": "who", "cut": "wipe", "night": True}]
        times = [(n, t) for n in range(4) for t in (0.2, 1.0, 2.8)]
        self.assertEqual(self.draw(shots, times), self.draw(shots, times[::-1])[::-1])

    def test_everything_can_be_done_by_the_second_person_and_with_a_thing(self):
        shots = [{"with": "kid", "with_does": act, "with_feels": "proud", "thing": thing} for act in cartoon.ACTS for thing in ("", "ball")]
        self.draw(shots, [(n, t) for n in range(len(shots)) for t in (0.1, 1.6)])

    def test_everything_can_happen_to_a_thing_from_the_first_moment_on(self):
        shots = [{"thing": "ball", "thing_does": move, "alive": True, "with": other} for move in cartoon.MOVES for other in ("", "kid")]
        self.draw(shots, [(n, t) for n in range(len(shots)) for t in (0, 1.03, 2.4)])

    def test_the_second_person_stays_in_the_picture_on_their_own_side(self):
        alone = [{"does": d} for d in ("runs", "climbs", "knocks", "locks the door", "pushes", "pulls", "digs", "falls")]
        with_it = [{"thing": "ball", "does": d} for d in ("runs", "climbs", "pushes", "pulls", "digs", "falls", "hides", "sleeps", "sits down", "is stuck")]
        moves = [{"thing": "ball", "thing_does": m} for m in ("climbs on", "opens the door", "grabs", "hides behind", "follows", "sits in your chair", "waves", "chases", "hits")]
        shots = [*alone, *with_it, *moves, {"thing": "ball", "also": "ball", "with_does": None}]
        right = (560, 0, 520, 1920)
        seen = [self.draw([{"with": other, **s} for s in shots], [(n, 2.5, right) for n in range(len(shots))]) for other in ("kid", "grandma")]
        self.assertEqual([shots[n] for n, (a, b) in enumerate(zip(*seen)) if a == b], [])
        # The one who was on the left in the first picture of a scene is still there when the other one is played first.
        left = (0, 0, 400, 1920)
        seen = [self.draw([x for s in shots for x in ({"who": other, "with": "mom", "cut": "fade"}, {"with": other, **s})], [(2 * n + 1, 2.5, left) for n in range(len(shots))]) for other in ("kid", "grandma")]
        self.assertEqual([shots[n] for n, (a, b) in enumerate(zip(*seen)) if a == b], [])

    def test_whoever_falls_beside_somebody_stays_inside_the_picture(self):
        edge = (0, 1600, 6, 260)  # Here only the ground may be, whoever it is that lies there.
        falls = [self.draw([{"who": who, "with": "kid", "does": "falls", "camera": "zoom in"}], [(0, 2.5, edge), (0, 2.5)]) for who in ("dad", "mom")]
        self.assertEqual(falls[0][0], falls[1][0])
        self.assertNotEqual(falls[0][1], falls[1][1])

    def test_two_people_do_something_together(self):
        pairs = ("dances with", "argues", "pulls away", "whispers", "sneaks", "waves")
        shots = [{"with": "kid", "does": d, "thing": t} for d in pairs for t in ("", "ball")]
        times = [(n, t) for n in range(len(shots)) for t in (0.4, 2.2)]
        made = self.draw(shots, times)
        self.assertEqual(made, self.draw(shots, times[::-1])[::-1])
        self.assertEqual(len(set(made)), len(made))
        # It does not matter of whom of the two it is said, and the other one takes part.
        for act in ("dances with", "argues", "pulls away"):
            halves = [(n, 2, part) for part in ((0, 0, 400, 1920), (680, 0, 400, 1920)) for n in range(3)]
            left, right = zip(*[iter(self.draw([{"with": "kid", "cut": "fade", **s} for s in ({}, {"does": act}, {"with_does": act})], halves))] * 3)
            self.assertNotIn(left[0], left[1:], act)
            self.assertNotIn(right[0], right[1:], act)
        # Nobody has to be there for it.
        self.draw([{"does": d, "with": "", "thing": t} for d in pairs for t in ("", "ball")], [(n, 1.5) for n in range(12)])

    def test_somebody_who_is_followed_can_speak(self):
        self.draw([{"thing": "ball", "thing_does": "follows", "alive": True, "speaker": s, "with": w} for s in ("mom", "kid") for w in ("", "kid")], [(n, 1.0) for n in range(4)])

    def test_what_the_second_person_does_and_who_speaks_is_seen(self):
        two = {"with": "kid"}
        stands, cheers, mom, kid = self.draw([two, {**two, "with_does": "cheers"}, {**two, "speaker": "mom"}, {**two, "speaker": "kid"}], [(n, 1.6, (600, 500, 480, 900)) for n in range(4)])
        self.assertEqual(len({stands, cheers, mom, kid}), 4)

    def test_who_enters_is_not_there_yet_and_who_leaves_is_gone(self):
        right, left = (640, 500, 440, 600), (0, 500, 420, 600)
        two = {"with": "kid", "place": "nowhere"}
        shots = [{"place": "nowhere"}, {**two, "enters": "with"}, {**two, "leaves": "with"}, two, {**two, "leaves": "both"}]
        start = [(n, 0, right) for n in range(4)]
        made = self.draw(shots, start + [(1, 2.9, right), (2, 2.9, right), (3, 2.9, right), (4, 2.9, left), (3, 2.9, left)])
        self.assertNotEqual(made[1], made[3])
        self.assertNotEqual(made[5], made[6])
        self.assertNotEqual(made[7], made[8])

    def test_the_end_of_a_story_has_no_button(self):
        button = (200, 720, 680, 140)
        story, other, channel = self.draw([{"end": "THE END", "who": "nobody"}, {"end": "The End", "who": "nobody"}, {"end": "FUNNY CATS", "who": "nobody"}], [(0, 1.5, button), (1, 1.5, button), (2, 1.5, button)])
        self.assertNotEqual(story, channel)

    def test_the_stage_knows_the_fields(self):
        text = (STAGE / "play.js").read_text(encoding="utf-8")
        for name in (*EMPTY, "speaker"):
            self.assertRegex(text, rf"\bs\.{name}\b", name)
        for name in ("close on with", "fade", "wipe"):
            self.assertIn(f"'{name}'", text)


if __name__ == "__main__":
    unittest.main()
