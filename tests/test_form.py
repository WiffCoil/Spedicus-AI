"""How things are built, move, change and are framed in an art style of his own; see stage/form.js."""
import json
import re
import shutil
import subprocess
import unittest

from spedicus.agent import stage_worker
from spedicus.agent.stage_worker import STAGE

FORMS, MOTIONS = ("true", "round", "angular", "wavy", "tall", "wide", "paperdoll"), ("smooth", "twos", "threes", "stopmotion", "swing", "jitter")
CHANGES, BORDERS = ("cut", "wipe", "fade", "page", "curtain", "iris", "tear", "drip"), ("none", "thin", "thick", "deckle", "vine", "stitched", "film", "arch")
# A browser without pictures: every pen writes down what it was told, and says so if a number is none.
STAND_IN = """
const seen=[],NAMES='moveTo lineTo quadraticCurveTo bezierCurveTo arc arcTo ellipse rect roundRect closePath beginPath stroke fill clip save restore translate rotate scale transform setTransform drawImage fillRect strokeRect setLineDash'.split(' ');
class CanvasRenderingContext2D{constructor(q){this.canvas=q}getTransform(){return{a:1,b:0,c:0,d:1,e:0,f:0}}createLinearGradient(...a){if(!a.every(Number.isFinite))throw Error('gradient');return{addColorStop(k,q){if(!(k>=0&&k<=1)||/NaN|undefined/.test(q))throw Error('color '+q)}}}}
for(const n of NAMES)CanvasRenderingContext2D.prototype[n]=function(...a){for(const v of a.flat())if(typeof v=='number'&&!Number.isFinite(v))throw Error(n+' '+a);seen.push(n)};
class HTMLCanvasElement{get width(){return this.w}set width(v){this.w=v}get height(){return this.h}set height(v){this.h=v}getContext(){return this.pen||=new CanvasRenderingContext2D(this)}}
const document={createElement:()=>new HTMLCanvasElement()},cv=Object.assign(new HTMLCanvasElement(),{width:1080,height:1920});let c=cv.getContext('2d');
"""


class FormTests(unittest.TestCase):
    def run_js(self, code):
        if not (node := shutil.which("node")):
            self.skipTest("node is not here")
        done = subprocess.run([node, "-e", STAND_IN + (STAGE / "form.js").read_text(encoding="utf-8") + ";console.log(JSON.stringify((()=>{" + code + "})()))"], capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr[-1500:])
        return json.loads(done.stdout)

    def test_both_stages_and_the_player_load_it(self):
        page, player = (STAGE / "index.html").read_text(encoding="utf-8"), (STAGE / "live.html").read_text(encoding="utf-8")
        self.assertEqual(page.count("'form'"), 2)
        self.assertIn("/live/stage/form.js", player)
        self.assertIn("form.js", stage_worker.FILES)
        code = (STAGE / "form.js").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"\beval\b|new Function|innerHTML", code))  # The player forbids it.
        for name in ("play.js", "act.js", "live.js"):
            self.assertIn("FORM.take(", (STAGE / name).read_text(encoding="utf-8"))

    def test_whatever_is_wrong_in_a_design_becomes_a_default(self):
        bad = {"a": None, "b": {"form": "constructor", "bend": "1e9", "motion": 7, "change": "</script>", "border": ["arch"], "palette": ["red", 5, None], "ground": "url(x)", "line_color": "#12345", "weight": -4},
               "c": {"form": "tall", "bend": 99, "palette": ["#ffffff", "#000000", "#808080"] * 5, "ground": "#ABCDEF"}}
        got = self.run_js(f"FORM.take({json.dumps(bad)});return ['a','b','c'].map(FORM.of)")
        for q in got[:2]:
            self.assertEqual([q[n] for n in ("form", "bend", "motion", "change", "border")], ["true", .5, "smooth", "cut", "none"])
            self.assertTrue(all(re.fullmatch(r"#[0-9a-f]{6}", v) for v in (q["ground"], q["line"], *q["palette"])))
            self.assertGreaterEqual(len(q["palette"]), 3)
        self.assertEqual((got[1]["weight"], got[2]["bend"], got[2]["ground"], got[2]["form"], len(got[2]["palette"])), (0, 1, "#ABCDEF", "tall", 7))
        self.assertEqual(self.run_js("FORM.take(undefined);FORM.take(null);return [FORM.of('x'),FORM.of(undefined),FORM.of('toString')]"), [None] * 3)

    def test_a_line_that_turns_back_on_itself_stays_where_it_is(self):
        far = self.run_js("""const far=[],P=CanvasRenderingContext2D.prototype,was=P.arcTo;FORM.take({r:{form:'round',bend:.3}});let made;P.arcTo=function(x,y,X,Y,r){const p=made[made.findIndex(q=>q[0]==x&&q[1]==y)-1]||made.at(-1),A=Math.hypot(p[0]-x,p[1]-y),E=Math.hypot(X-x,Y-y),t=Math.acos(Math.max(-1,Math.min(1,((p[0]-x)*(X-x)+(p[1]-y)*(Y-y))/(A*E||1))));if(r)far.push(r/Math.tan(t/2)/Math.min(A,E));return was.call(this,x,y,X,Y,r)};
          return (()=>{const f=(l)=>{made=l;FORM.use('r',1);c.beginPath();l.forEach((q,i)=>i?c.lineTo(...q):c.moveTo(...q));c.closePath();c.fill();FORM.use()};for(const e of [0,1e-4,.01,.3,4,60])f([[0,0],[100,0],[20,e],[-40,50]]);return far.concat(far.length)})()""")
        self.assertGreater(far[-1], 6)
        self.assertTrue(all(v < .5 for v in far[:-1]), far)  # The rounding begins on the line itself, and not somewhere outside of the picture.

    def test_without_a_design_nothing_changes(self):
        got = self.run_js("""const p=CanvasRenderingContext2D.prototype,was=NAMES.map(n=>p[n]),look={},d={pic:1},g={S:9},v={lean:.1};FORM.use('crayon',1);FORM.use('',2);const shots=[{},{cut:'fade',look:'crayon'},{cut:'wipe'}];FORM.plan(shots);
          FORM.over(shots[1],0,1,2);FORM.before(shots[1],0,2,()=>{throw Error('drawn')});const f=()=>1;
          return [NAMES.every((n,i)=>p[n]===was[i]),FORM.now,FORM.high(),FORM.joint(),FORM.hip(),FORM.tag(),FORM.kin(look)===look,FORM.thing(d)===d,FORM.build(g).S,FORM.sway(v,1,true)===v,Object.values(FORM.nudge('x')),FORM.hold('crayon',2),FORM.lay(),shots.some(s=>s.change||s.change_next),FORM.solid(f)===f,FORM.border('crayon'),seen.length]""")
        self.assertEqual(got, [True, None, 1, .42, 0, "", True, True, 9, True, [0, 0, 0], 2, False, False, True, False, 0])

    def test_every_build_is_another_one_and_the_pen_is_put_back(self):
        got = self.run_js(f"""const p=CanvasRenderingContext2D.prototype,was=NAMES.map(n=>p[n]),all={{}};for(const f of {json.dumps(FORMS)})for(const b of [0,1])FORM.take({{[f+b]:{{form:f,bend:b}}}});
          for(const f of {json.dumps(FORMS)})for(const b of [0,1]){{FORM.use(f+b,.4);const g=FORM.build({{S:100,C:90,W:80,H:90,ar:20,lr:30,lx:40,hip:-250}});seen.length=0;
            c.beginPath();c.moveTo(0,0);c.lineTo(100,0);c.lineTo(100,0);c.quadraticCurveTo(200,50,100,100);c.bezierCurveTo(90,90,20,120,0,100);c.closePath();c.fill();c.beginPath();c.arc(50,50,0,0,6.3);c.ellipse(50,50,40,20,.3,0,3,true);c.stroke();c.beginPath();c.roundRect(0,0,50,90,[8,8,0,0]);c.rect(0,0,0,0);c.clip();c.beginPath();c.lineTo(5,5);c.lineTo(9,9);c.stroke();
            FORM.pin(1,2);all[f+b]=[FORM.high(),g.S,g.W,g.lr,seen.join()];FORM.use('',1);if(!NAMES.every((n,i)=>p[n]===was[i]))throw Error(f)}}return all""")
        self.assertEqual(got["true0"], got["true1"])
        self.assertEqual(len({json.dumps(got[f + "1"]) for f in FORMS}), len(FORMS))
        for f in FORMS[1:-1]:  # A paper doll is flat or is not, everything else can be more or less so.
            self.assertGreater(abs(got[f + "1"][1] - 100), abs(got[f + "0"][1] - 100), f)
        self.assertTrue(got["tall1"][0] > 1 > got["wide1"][0] and got["tall1"][1] < 100 < got["wide1"][1])

    def test_pictures_are_held_equally_long(self):
        got = self.run_js(f"""const all={{}};for(const m of {json.dumps(MOTIONS)}){{FORM.take({{[m]:{{motion:m}}}});const h=FORM.hold(m,2),poses=[],start=7.3333333;for(let n=0;n<240;n++){{const t=(n+220)/30-start,r=FORM.rest(t,h);if(r<-1e-6||r>(h-1)/30+1e-6)throw Error(m+n);poses.push(Math.round((t-r)*3000))}}
          const step=T=>FORM.step(m,T,'dad');all[m]=[h,Math.max(...Object.values(poses.reduce((a,p)=>(a[p]=(a[p]||0)+1,a),{{}}))),step(1).x!=0,step(1).x==step(1.01).x,step(1).x!=step(1.2).x,Math.max(...Array.from({{length:300}},(_,i)=>Math.max(Math.abs(step(i/30).x),step(i/30).y)))]}}return all""")
        self.assertEqual({m: v[:2] for m, v in got.items()}, {"smooth": [1, 1], "twos": [2, 2], "threes": [3, 3], "stopmotion": [3, 3], "swing": [1, 1], "jitter": [2, 2]})  # No more than a tenth of a second, so the mouth still fits the voice.
        for m, v in got.items():
            self.assertEqual(v[2:5], [True] * 3 if m in ("stopmotion", "jitter") else [False, True, False], m)
            self.assertLess(v[5], 8, m)

    def test_every_change_and_border_can_be_drawn(self):
        got = self.run_js(f"""const all={{}};let drew=0;for(const f of {json.dumps(CHANGES)}){{FORM.take({{[f]:{{change:f}}}});const s=[{{look:f}},{{look:f,cut:'wipe',number:1}},{{look:f,number:2}}];FORM.plan(s);drew=0;FORM.before(s[1],.1,2,()=>drew++);FORM.before(s[1],.2,2,()=>drew++);
            all[f]=[s[1].change&&s[1].change.change,!!s[0].change_next,!!s[2].change,drew,...[0,.2,.5,.9].map(k=>FORM.change(s[1].change,k,0)),FORM.change(s[1].change,1,0),FORM.change(s[1].change,0,1),FORM.change(s[1].change,1,1)]}}
          for(const b of {json.dumps(BORDERS)})for(const w of [0,1]){{seen.length=0;all[b]=FORM.border({{border:b,weight:w}},c);if(all[b]!=seen.length>0)throw Error(b)}}return all""")
        for f in CHANGES:
            older = f in ("wipe", "page", "tear", "drip")  # These need the picture before, and it is drawn once.
            self.assertEqual(got[f], [f, True, False, int(older), *[f != "cut"] * 4, False, False, f in ("fade", "curtain", "iris")], f)
        self.assertEqual([b for b in BORDERS if not got[b]], ["none"])

    def test_a_style_in_the_middle_of_a_scene_melts_in(self):
        got = self.run_js("FORM.take({a:{change:'curtain'}});const s=[{},{look:'a'},{look:'a'},{}];FORM.plan(s);return s.map(q=>q.change?q.change.change:'')")
        self.assertEqual(got, ["", "melt", "", "melt"])


if __name__ == "__main__":
    unittest.main()
