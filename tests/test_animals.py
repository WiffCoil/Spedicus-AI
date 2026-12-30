import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from spedicus.agent import realistic, silent, stage_worker

STAGE = realistic.STAGE
# Paints every animal and every mood of its face, and says how many pixels are there and how many of them another face changes.
LOOKS = """const {chromium}=require('playwright'),fs=require('fs');(async()=>{const b=await chromium.launch(),p=await b.newPage();await p.setContent('<body></body>');
await p.addScriptTag({content:fs.readFileSync(process.argv[2],'utf8')});
console.log(JSON.stringify(await p.evaluate(()=>Object.fromEntries(ANIMALS.names.map(n=>{const[w,h]=ANIMALS.size(n),paint=(coat,o)=>{const q=document.createElement('canvas');q.width=w;q.height=h;const x=q.getContext('2d');
ANIMALS.draw(x,n,coat);if(o)ANIMALS.face(x,n,coat,o);return x.getImageData(0,0,w,h).data};
const calm=paint(),other=d=>{let k=0;for(let i=0;i<d.length;i+=4)if(Math.abs(d[i]-calm[i])+Math.abs(d[i+1]-calm[i+1])+Math.abs(d[i+2]-calm[i+2])+Math.abs(d[i+3]-calm[i+3])>24)k++;return k};
let edge=0;for(let i=0;i<calm.length/4;i++){const X=i%w,Y=i/w|0;if((!X||!Y||X==w-1||Y==h-1)&&calm[i*4+3]>40)edge++}
return[n,{size:[w,h],edge,coats:ANIMALS.coats(n),again:other(paint('',{})),moods:['happy','scared','sad','angry','tired','surprised'].map(feels=>other(paint('',{feels}))),talk:other(paint('',{talk:1,T:.2})),blink:other(paint('',{blink:true}))}]})))));await b.close()})().catch(e=>{console.error(e.message);process.exit(3)})"""


class AnimalTests(unittest.TestCase):
    def looks(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not here")
        paths = os.pathsep.join(filter(None, (os.environ.get("NODE_PATH"), str(Path(node).resolve().parents[1] / "lib/node_modules"))))
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "looks.js").write_text(LOOKS, encoding="utf-8")
            done = subprocess.run([node, str(Path(temp) / "looks.js"), str(STAGE / "animals.js")], capture_output=True, text=True, timeout=120, env={**os.environ, "NODE_PATH": paths})
        if re.search(r"Cannot find module 'playwright'|Executable doesn't exist", done.stderr):
            self.skipTest("no browser is here")
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_the_animals_and_their_faces(self):
        made = self.looks()
        self.assertEqual(set(made), set(realistic.PAINTED))
        for name, animal in made.items():
            with self.subTest(name):
                self.assertEqual(animal["edge"], 0)  # Nothing is cut off.
                for coat in animal["coats"][1:]:
                    self.assertTrue((realistic.READY / "coats" / f"{name}_{coat}.webp").is_file(), coat)
                self.assertGreater(min(animal["moods"][1:]), 500)  # Every feeling is seen, and so are speaking and blinking.
                self.assertGreater(min(animal["talk"], animal["blink"]), 200)
                self.assertLess(animal["again"], 1500)  # The same face again covers the one that is there.

    def test_the_picture_is_as_large_as_the_drawing(self):
        text = (STAGE / "animals.js").read_text(encoding="utf-8")
        for name in realistic.PAINTED:
            wide, high = map(int, re.search(rf"^{name}:\{{cut:\[-?\d+,-?\d+,(\d+),(\d+)\]", text, re.M).groups())
            for file in (realistic.READY / f"{name}.webp", *(realistic.READY / "coats").glob(f"{name}_*.webp")):
                head = file.read_bytes()[:30]
                self.assertEqual((head[:4], head[12:16]), (b"RIFF", b"VP8X"))
                self.assertEqual((int.from_bytes(head[24:27], "little") + 1, int.from_bytes(head[27:30], "little") + 1), (wide, high), file.name)

    def test_the_color_comes_from_the_words(self):
        cat = realistic.find("cat")
        for words, coat in {"black": "cat_black", "a small grey cat with a red scarf": "cat_grey", "fluffy, white, blue eyes": "cat_white", "a cat with black fur": "cat_black", "black and white": "cat_black", "gray kitten": "cat_grey",
                            "orange": "cat", "wearing a black hat": "cat", "white paws": "cat", "": "cat", "purple": "cat", "dressed in black": "cat"}.items():
            self.assertEqual(realistic.coat(cat, words).stem, coat, words)
        self.assertEqual(realistic.find("black cat").stem, "cat_black")
        self.assertEqual(realistic.find("polar bear").stem, "bear_white")
        self.assertIsNone(realistic.find("black cat", loose=False))  # It is no thing of its own, only a cat.
        self.assertEqual(realistic.coat(realistic.find("frog"), "black"), realistic.find("frog"))
        for name, coat in {"yellow puppy": "dog_golden", "brown dog": "dog", "white bunny": "rabbit_white", "black pony": "horse_black", "red bird": "bird_red", "blue bird": "bird", "yellow duck": "duck_golden", "red fox": "fox", "brown rat": "rat_brown"}.items():
            self.assertEqual(realistic.find(name).stem, coat, name)

    def test_the_stage_is_told_which_animal_it_is(self):
        self.assertEqual(realistic.art(realistic.find("cat"))["animal"], ["cat", ""])
        self.assertEqual(realistic.art(realistic.find("white mouse"), True)["animal"], ["mouse", "white"])
        for name in ("teddy bear", "frog", "bread"):
            self.assertNotIn("animal", realistic.art(realistic.find(name)))
        with tempfile.TemporaryDirectory() as home:  # What somebody painted here has a face that is not known.
            own = realistic.kept("cat", home)
            own.parent.mkdir()
            own.write_bytes(b"mine")
            self.assertNotIn("animal", realistic.art(realistic.find("cat", home)))
            self.assertEqual(realistic.find("black cat", home), own)

    def test_silent_films_know_where_the_eyes_are(self):
        for name in realistic.PAINTED:
            self.assertEqual(len(silent.EYES[name]), 2)
            for x, y, r in silent.EYES[name]:
                self.assertTrue(0 < x - r and x + r < 1 and 0 < y < .6 and .03 < r < .15, name)

    def test_the_drawings_are_brought_along(self):
        self.assertIn("animals.js", stage_worker.FILES)
        for page in ("index.html", "live.html"):
            text = (STAGE / page).read_text(encoding="utf-8")
            self.assertLess(text.index("animals"), text.index("play", text.index("animals") - 1), page)


if __name__ == "__main__":
    unittest.main()
