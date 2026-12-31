"""Painted people for the cartoons and films."""
import base64
import json
import re
import shutil
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

from . import addons, paint

STAGE = Path(__file__).with_name("stage")
READY = STAGE / "folk"
SIDE = 1024
DRAW = """<!doctype html><meta charset="utf-8"><body><script src="people.js"></script><script src="form.js"></script><script src="stage.js"></script><script src="hair.js"></script><script src="face.js"></script>
<script src="body.js"></script><script>{
const look=LOOK,back='BACK',SIDE=1024,calm={eyes:'open',mouth:'flat',look:[0,0],t:0};cv.width=cv.height=SIDE;
c.fillText=c.strokeText=()=>{}; // Numbers on clothes would be painted wrong.
// Draw something, see how large it is, and draw it again as large as it fits. Returns the picture and where its own point 0,0 is.
function fit(draw,wide,high){const show=(s,x,y)=>{c.setTransform(1,0,0,1,0,0);c.clearRect(0,0,SIDE,SIDE);c.setTransform(s,0,0,s,x,y);draw()};show(.5,512,700);
  const d=c.getImageData(0,0,SIDE,SIDE).data;let l=SIDE,r=0,t=SIDE,b=0;for(let i=3,n=0;i<d.length;i+=4,n++)if(d[i]>99){const x=n%SIDE,y=n/SIDE|0;l=Math.min(l,x);r=Math.max(r,x);t=Math.min(t,y);b=Math.max(b,y)}
  const s=.5*Math.min(wide/(r-l),high/(b-t)),x=512-((l+r)/2-512)*s/.5,y=512-((t+b)/2-700)*s/.5;show(s,x,y);c.setTransform(1,0,0,1,0,0);c.globalCompositeOperation='destination-over';c.fillStyle=back;c.fillRect(0,0,SIDE,SIDE);c.globalCompositeOperation='source-over';
  return{picture:cv.toDataURL(),scale:s,x,y}}
const bare={...look,extras:(look.extras||[]).filter(e=>!['beard','earrings','specs','shades','mask','eyepatch'].includes(e))};delete bare.hat;
if(['long','braids','ponytail','bob','afro','curly'].includes(bare.cut))bare.cut='bun';
const arms=[-1,1].map(d=>[d*350,-450,0,'flat']);if(bare.wear=='space')bare.hat='headband'; // Without a hat it wears a bowl of glass.
const body=fit(()=>guy(0,0,1,{arms,breathe:0,face:calm},bare),940,960);
const face=fit(()=>{rr(-50,60,100,190,20,look.skin||SKIN,7);head(0,0,1,calm,look)},900,900);
document.body.innerHTML='<pre>'+JSON.stringify({body,face})+'</pre>'}
</script>"""


def drawn(box, look, back):
    """The person as the drawn stage shows it: {"body", "face"}, each with its picture, scale and place."""
    stage = addons.get(box.home, "stage", box.stopping, box.online, box.tell)
    program = next(p for p in stage.glob("chrome-headless-shell*/chrome-headless-shell*") if p.suffix in ("", ".exe"))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        page = Path(temp) / "page.html"
        page.write_text(DRAW.replace("LOOK", json.dumps(look), 1).replace("BACK", back, 1).replace('src="', f'src="{STAGE.as_uri()}/'), encoding="utf-8")
        said = addons.run([program, "--no-first-run", "--allow-file-access-from-files", f"--user-data-dir={temp}/user", "--dump-dom", page.as_uri()], box.stopping, 60)
    made = json.loads(said.partition("<pre>")[2].partition("</pre>")[0])
    for part in ("body", "face"):
        made[part]["picture"] = base64.b64decode(made[part]["picture"].partition(",")[2])
    return made


BACKS = {"blue": "#1e3cdc", "green": "#14d23c"}
COLORS = {"white": "#f8f8f8", "light gray": "#c8ccd4", "gray": "#8f929c", "dark gray": "#4a4c56", "black": "#1e1c26", "silver": "#b9c4cf", "red": "#dc3a2c", "dark red": "#a82424", "crimson": "#b52a5a",
          "orange": "#ff8a28", "yellow": "#ffd23c", "ochre yellow": "#c49a42", "golden brown": "#b8803c", "beige": "#dcc8a0", "brown": "#7a4e30", "dark brown": "#46302a", "ginger": "#c06a2a", "auburn": "#8a3b1e",
          "olive green": "#74864e", "green": "#3a8f5e", "bright green": "#5ac850", "dark green": "#2c6446", "teal": "#18b0a4", "dark teal": "#2e7484", "light blue": "#6ab4f4", "blue": "#4070d0", "dark blue": "#30468c",
          "navy blue": "#262e52", "purple": "#8c50c0", "light purple": "#a27ad8", "dark purple": "#4e3e78", "pink": "#e8609a", "dark pink": "#c23a6e"}
SKINS = {"very pale": "#ffe0c8", "fair": "#ffc9a0", "tan": "#e0a878", "light brown": "#c08858", "brown": "#a06844", "deep dark brown": "#78482e", "green": "#9cc476", "blue": "#8fb8e0"}
WEAR = {
    "hoodie": "a {top} hoodie with white strings and a {top2} front pocket", "tee": "a {top} T-shirt with short sleeves and wide {top2} stripes", "shirt": "a {top} buttoned shirt with a collar and a brown leather belt",
    "sweater": "a {top} knitted sweater with a white zigzag line on the chest", "jacket": "an open {top} jacket with a {top2} collar over a white T-shirt", "suit": "a {top} suit jacket with lapels, buttoned, over a white shirt",
    "dress": "a {top} dress with short sleeves, a {top2} belt and small white flowers on its skirt", "cardigan": "a {top} knitted cardigan with buttons and pockets over a white blouse",
    "overalls": "{top2} denim overalls over a {top} T-shirt", "coat": "a long open {top} laboratory coat with pockets over a {top2} shirt", "apron": "a {top} cook's jacket with short sleeves and a long {top2} apron",
    "uniform": "a {top} uniform shirt with a collar, {top2} shoulder pieces and a black leather belt", "robe": "a long {top} robe down to the feet with wide sleeves and {top2} trim",
    "sport": "a {top} sleeveless sports jersey with {top2} stripes at the sides, plain without any number, bare arms", "armor": "shining {top} steel knight's armor on body, arms and hands with a small {top2} shield on the chest",
    "pirate": "a long open {top} pirate's coat with golden buttons, golden trim and wide turned-up cuffs over a white ruffled shirt with an open collar, a broad black belt with a big golden buckle",
    "space": "a {top} space suit with {top2} stripes, gloves, a control box on the chest and a round metal neck ring"}
HATS = {"cap": "baseball cap", "straw": "wide straw hat of a farmer", "helmet": "hard hat of yellow plastic", "chef": "tall white cook's hat", "crown": "crown of shining gold with jewels", "beanie": "knitted beanie with a pompom",
        "top": "black top hat", "wizard": "tall pointed wizard's hat with golden stars", "pirate": "black pirate hat with a skull and a red feather", "cowboy": "brown leather cowboy hat", "police": "dark blue police cap with a golden badge",
        "fire": "red shining firefighter's helmet of hard plastic with a golden shield", "party": "colorful pointed party hat", "headband": "red sports headband"}
CUTS = {"tuft": "short {} hair with a tuft standing up", "side": "short {} hair parted at the side", "short": "short {} hair", "spiky": "spiky {} hair", "curly": "very curly {} hair", "afro": "a big round {} afro", "long": "long open {} hair",
        "ponytail": "{} hair in one ponytail at the side", "braids": "{} hair in two braids", "bob": "a chin-length {} bob with bangs", "bun": "{} hair in a bun on top of the head", "bald": "a bald head with a little {} hair at the sides", "mohawk": "a {} mohawk"}
EXTRAS = {"specs": "round glasses with clear lenses", "shades": "dark sunglasses", "beard": "a big full {} beard and mustache", "mustache": "a thick {} mustache", "freckles": "freckles", "earrings": "small golden earrings",
          "eyepatch": "a black eyepatch over the eye on the right of the picture", "mask": "a mask of cloth around the eyes with holes for the eyes", "wrinkles": "many wrinkles", "blush": "red cheeks",
          "tie": "a tie", "bow": "a bow tie", "scarf": "a knitted scarf", "cape": "a long cape that hangs down behind the back", "badge": "a golden badge on the chest", "stethoscope": "a stethoscope around the neck"}
WORN = ("tie", "bow", "scarf", "cape", "badge", "stethoscope")


def color(code, names=COLORS):
    parts = [int(code[n:n + 2], 16) for n in (1, 3, 5)]
    return min(names, key=lambda name: sum((a - int(names[name][n:n + 2], 16)) ** 2 for a, n in zip(parts, (1, 3, 5))))


def words(name, look):
    """The look in words: what the drawing shows is not always understood. Returns (who, the head, the clothes)."""
    extras, wear = look.get("extras", []), look.get("wear", "hoodie")
    code = {"skin": "#ffc9a0", "hair": "#5a2d1e", "top": "#18b3a6", "top2": "#0f8c86", "legs": "#3b4fa8", "shoe": "#e8432e", **{k: v for k, v in look.items() if re.fullmatch("#[0-9a-fA-F]{6}", str(v))}}
    named, hero = {k: color(v) for k, v in code.items()}, wear == "sport" and "cape" in extras
    named["top2"] = "a little darker" if named["top"] == named["top2"] else named["top2"]
    sex = "man" if {"beard", "mustache"} & set(extras) else "woman" if "lash" in extras or wear == "dress" else "person"
    age = {"kid": "a child of nine years", "teen": f"a young {sex} of nineteen years", "old": f"an old {sex} of seventy-five years with aged skin"}.get(look.get("age"), f"a grown {sex} of about thirty years")
    build = {"slim": "slim", "broad": "strong with broad shoulders", "round": "round with a big belly"}.get(look.get("build"), "of normal build")
    who = f"{age}" + ("" if name == "you" else f", a {name}") + f", {build}, with {color(code['skin'], SKINS)} skin"
    hair = named["hair"].replace("light gray", "white").replace("beige", "blond")
    head = [CUTS.get(look.get("cut"), CUTS["short"]).format(hair), *(EXTRAS[e].format(hair) for e in extras if e in EXTRAS and e not in WORN)]
    if look.get("hat") in HATS:
        head.append(f"a {named['top'] + ' ' if look['hat'] == 'cap' else ''}{HATS[look['hat']]}")
    skirt, short = wear == "cardigan" and "lash" in extras, not hero and wear == "sport" or look.get("age") == "kid" and wear == "tee"
    legs = "" if wear in ("dress", "robe") else f"a {named['legs']} skirt down to the knees" if skirt else f"{named['legs']} shorts" if short else f"steel armor on the legs" if wear == "armor" else \
        "space suit trousers" if wear == "space" else f"long {named['legs']} trousers"
    boots = "boots" if wear in ("space", "armor", "overalls") or hero or look.get("hat") in ("pirate", "fire") else "shoes"
    top = "a tight {top} superhero suit with long sleeves, a {top2} star on the chest, a {top2} belt" if hero else WEAR.get("pirate" if look.get("hat") == "pirate" and wear in ("jacket", "coat", "shirt") else wear, WEAR["hoodie"])
    head += [str(look["face_words"])[:300]] if look.get("face_words") else []
    if look.get("clothes"):  # Said by somebody who knows better than a drawing can show it.
        return who, ", ".join(head), str(look["clothes"])[:300]
    return who, ", ".join(head), ", ".join(filter(None, (top.format(**named), legs, f"{named['shoe']} {boots}", *(EXTRAS[e] for e in extras if e in WORN))))


def tint(code, at):
    """How much more of green (1) or blue (2) than of the others."""
    parts = [int(code[n:n + 2], 16) for n in (1, 3, 5)]
    return parts[at] - max(parts[:at] + parts[at + 1:])


def backs(look):
    """Behind the body and behind the head: blue, but green for blue and purple things."""
    clothes = [str(look.get(k, d)) for k, d in (("top", "#18b3a6"), ("top2", "#0f8c86"), ("legs", "#3b4fa8"), ("shoe", "#e8432e"))]
    bluish = look.get("hat") in ("police", "wizard") or max(tint(look.get(k, "#5a2d1e"), 2) for k in ("skin", "hair")) > 40
    return "green" if max(tint(c, 2) for c in clothes) > 40 and max(tint(c, 1) for c in clothes) < 60 else "blue", "green" if bluish else "blue"

STYLE = ("as a character in a big-budget 3D animated family film: smooth clean skin without pores, hair in large soft locks, simple fabric without fine texture, slightly large eyes, not photorealistic, soft even white light from the front, friendly appealing features, no outlines, not a drawing. "
         "The background is one perfectly flat solid pure {back} color like a chroma key screen, without floor, shadow or gradient, and none of its color shines onto the person. No text.")
BODY = "The same person as in the picture in the same pose, size and place, remade " + STYLE + (" It is {who}. Clothes: {clothes}. The whole body from hair to shoes is visible, standing straight, facing the camera, "
        "both arms stretched out horizontally to the sides with flat hands, legs straight and slightly apart, calm face.")
BARE = ("The same picture, but the head, the hair and the neck are gone, as in ghost mannequin photography of clothes. Above the open empty collar there is only the flat pure {back} background, and one looks into the inside of the collar. "
        "All clothes, also those worn under others, the shoulders, both arms stretched out to the sides, the hands, the legs and the shoes stay exactly the same, in the same place and size. Clothes: {clothes}. No text.")
OPEN = ("Empty clothes on an invisible mannequin, exactly as in the picture: nothing sticks out of the collar, above it is only the flat pure {back} background. The open collar is clean and keeps its shape, and one sees its inside. "
        "Everything else stays the same, in the same place and size: the shoulders as low as they are, both arms stretched out to the sides, both hands, the legs, the shoes. Clothes: {clothes}. No head, no neck. No text.")
HEAD = "The same head as in the picture in the same place and size, remade " + STYLE + (" It is {who}. On the head: {head}. Only a head with a bare neck, like a wax head: the neck is a slim straight cylinder, below it there is nothing, no shoulders, no chest, no clothes. "
        "It looks straight at the camera, relaxed, mouth closed.")
FACE = ("The same picture of the same head in the same place and size, facing the camera, with the same neck, skin, {head}, on the same flat pure {back} background. Only the face changes, to a strongly exaggerated expression like in an animated film: {says}. "
        "No text.")
EDIT = ("The same picture of the same person in the same place, pose and size, with the same face, the same skin and the same soft white light. Only this changes: {wish}. Everything that this does not concern stays exactly as it is. "
        "The background is one perfectly flat solid pure {back} color, and none of it shines onto the person. No text.")
FEELINGS = {
    "happy": "laughing happily with a big open smile that shows the upper teeth, cheeks pushed up, eyes open and looking straight at the camera with clearly visible irises and pupils", "scared": "terrified, screaming with a wide open mouth, very wide open eyes, brows raised high",
    "angry": "furious, brows pulled down hard, wrinkled nose, bared clenched teeth", "sad": "very sad and crying, inner ends of the brows raised, corners of the mouth pulled down, trembling lower lip, tears on the cheeks",
    "surprised": "amazed, brows raised very high, wide open eyes, mouth a round open O", "tired": "exhausted and sleepy, heavy eyelids half closed, bags under the eyes, slack mouth a little open",
    "disgusted": "disgusted, nose wrinkled, eyes squinting, brows uneven, mouth open with the corners down and the tongue hanging out, as after a bad taste", "proud": "proud and sure of winning, chin up, closed smug one-sided smile, one brow raised, eyelids a little lowered",
    "embarrassed": "embarrassed, softly blushing, an awkward crooked smile with pressed teeth, worried brows, eyes looking to the side and down", "calm": "",
    "shut": "calm, both eyes completely closed with the eyelids down as in a blink, mouth closed, relaxed brows", "talk": "calm, speaking, the mouth open in the middle of the word 'ah' with the upper teeth visible, relaxed brows, eyes looking at the camera"}


NAMES = {"blue": "royal blue", "green": "bright green"}
ARM = {"slim": 80, "average": 92, "broad": 108, "round": 96}  # As in stage/body.js.
LEG = {"slim": 34, "average": 42, "broad": 44, "round": 50}
TRIES = 3


def plain(name):
    return " ".join(re.findall(r"[a-z0-9'-]+", str(name).lower()))


def find(name, home=None):
    """The folder of a painted person, or None. One's own comes before the ready one."""
    file = plain(name).replace(" ", "_")[:60]
    return next((folder for folder in ([Path(home) / "folk" / file] if home else []) + [READY / file] if file and (folder / "puppet.json").is_file()), None)


def pack(folder):
    """How the stage wants it."""
    return {"puppet": json.loads((Path(folder) / "puppet.json").read_text(encoding="utf-8")),
            "pictures": {file.stem: f"data:image/webp;base64,{base64.b64encode(file.read_bytes()).decode()}" for file in sorted(Path(folder).glob("*.webp"))}}


@contextmanager
def turn(box):
    """Whoever paints the ready ones takes turns on the graphics card. Spedicus himself paints one thing after another anyway."""
    turns, tries = getattr(box, "turns", None), 0
    if not turns:
        yield
        return
    while True:
        mine, tries = turns[tries % len(turns)], tries + 1
        try:
            mine.touch(exist_ok=False)
            break
        except (FileExistsError, PermissionError):
            try:
                if time.time() - mine.stat().st_mtime > 120:  # Whoever had the turn is gone.
                    mine.unlink()
            except OSError:
                pass
            time.sleep(0.2)
    try:
        yield
    finally:
        mine.unlink(missing_ok=True)


def worked(box, job, folder):
    tools = addons.get(box.home, "scenes", box.stopping, box.online, box.tell)
    file = Path(folder) / "job.json"
    file.write_text(json.dumps({"do": "puppet", **job}), encoding="utf-8")
    return json.loads(addons.work(tools, "picture", file, stopping=box.stopping))


def painted(box, to, like, says, check):
    """Paint until it is good, at most three times, and keep the best. says and like may be lists, one for each time. A painting that is there already stays. Returns what is wrong with it, or None."""
    if to.is_file():
        return None
    best, now = None, lambda some: some[min(len(some), TRIES - left) - 1] if isinstance(some, list) else some
    for left in reversed(range(TRIES)):
        try:
            with turn(box):
                made, work, _ = paint.paint(box, now(says), "square", like=now(like))
        except (addons.AddonError, paint.PaintError):  # The program sometimes breaks when others use the card as well.
            if box.stopping.is_set() or not left and not best:
                raise
            continue
        try:
            found = worked(box, {**check, "file": str(made)}, to.parent)
            if best is None or found.get("same", 0) > best.get("same", 0) or "wrong" not in found:
                best = found
                shutil.copy(made, to)
        finally:
            shutil.rmtree(work, ignore_errors=True)
        if "wrong" not in best:
            break
    return best.get("wrong")


def before(name, home):
    """The paintings that somebody was made from, as (folder, what puppet.json says), or None if they were not kept."""
    folder = find(name, home)
    if not folder or not all((folder / "paintings" / f"{part}.jpg").is_file() for part in ("body", "calm")):
        return None
    try:
        said = json.loads((folder / "puppet.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return (folder / "paintings", said) if {"drawn", "back"} <= set(said) else None


def make(box, name, look, to, tell=None, raw=None, critic=None, change=None):
    """Paint a whole person into the folder to: about 14 paintings. Returns whether that worked. raw: a folder that keeps the paintings, for a next time.
    critic(part, picture, words) looks at the body and at the calm face, and returns None or better words for "clothes" or "head".
    change: (what before() returned, the parts of "head" and "body" that change, the wish). Then the rest of the old paintings stays, so that it is still the same person."""
    tell, back = tell or (lambda text: None), backs(look)
    who, head, clothes = words(name, look)
    drawn_as = {"body": look, "face": look}
    if change:
        (there, old), parts, wish = change
        drawn_as = old["drawn"]  # A changed painting still has the size and place of the first drawing.
        back = back[0] if "body" in parts else old["back"][0], back[1] if "head" in parts else old["back"][1]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        work = Path(raw or temp)
        work.mkdir(parents=True, exist_ok=True)
        lines = {part: drawn(box, drawn_as[part], BACKS[b])[part] for part, b in zip(("body", "face"), back)}
        size = 1.08 if look.get("age") == "kid" else 0.98 if look.get("age") == "teen" else 0.95  # Of the head, as in stage/body.js.
        for part in ("body", "face"):
            (work / f"drawn-{part}.png").write_bytes(lines[part].pop("picture"))
        said = {"back": NAMES[back[1]], "who": who, "clothes": clothes, "head": head}
        eyes = lines["face"]["y"] + 6 * lines["face"]["scale"]
        sides = [lines["face"]["x"] + d * 56 * lines["face"]["scale"] for d in (-1, 1)]
        slim = look.get("cut") not in ("long", "bob") and "beard" not in look.get("extras", []) and [lines["face"]["x"], int(lines["face"]["y"] + 205 * lines["face"]["scale"]), 190 * lines["face"]["scale"]]
        jobs = [("body", "drawn-body", BODY, {"part": "body", "least": 0.66}),
                ("bare", "body", BARE, {"part": "bare", "least": 0.86, "neck": lines["body"]["y"] - 470 * lines["body"]["scale"]}), ("calm", "drawn-face", HEAD, {"part": "face", "least": 0.7, "slim": slim})]
        jobs += [(feeling, "calm", FACE.replace("{says}", says), {"part": "face", "least": 0.88, "calm": True, "eyes": eyes, "at": sides, "wide": 15 * lines["face"]["scale"], "shut": feeling in ("shut", "talk") or "shades" in look.get("extras", [])}) for feeling, says in FEELINGS.items() if says]
        if change:
            for part, file in (("body", "body"), ("body", "bare"), ("head", "calm")):
                if (there / f"{file}.jpg").is_file() and not (part in parts and file == "bare"):
                    shutil.copy(there / f"{file}.jpg", work / f"{'old-' if part in parts else ''}{file}.png")  # Whoever opens it looks at what is inside.
            if "body" not in parts and not (work / "bare.png").is_file():
                (work / "bare.none").touch()
            said["wish"] = wish
            jobs = [(p, f"old-{p}", EDIT, {**check, "least": 0.6}) if p == "body" and "body" in parts or p == "calm" and "head" in parts else (p, like, says, check) for p, like, says, check in jobs]
        for number, (part, like, says, check) in enumerate(jobs, 1):
            tell(f"Painting the {name}: picture {number} of {len(jobs)}.")
            if part == "bare" and not (work / "bare.png").is_file():
                if (work / "bare.none").is_file():
                    continue
                worked(box, {"part": "headless", "file": str(work / "body.png"), "to": str(work / "open.png"), "back": back[0], "body": lines["body"], "size": size}, temp)
            file, model, fresh = work / f"{part}.png", work / f"{like}.png", not (work / f"{part}.png").is_file()
            ground = back[part not in ("body", "bare")]
            for left in (2, 1, 0):
                now = {**said, "back": NAMES[ground]}
                asked = [says.format(**now), says.format(**{**now, "who": who.replace(f", a {name}", "")})] if part == "calm" else [says.format(**now)] * 2 + [OPEN.format(**now)] if part == "bare" else says.format(**now)
                shown = model.read_bytes()
                shown = [shown, shown, (work / "open.png").read_bytes()] if part == "bare" and fresh else shown
                wrong = painted(box, file, shown, asked, {**check, "back": ground, "like": str(model)})
                if wrong or not left or not critic or not fresh or part not in ("body", "calm"):
                    break
                try:
                    better = critic(part, file.read_bytes(), {k: said[k] for k in ("who", "head", "clothes")}) or {}
                    better = {k: str(better[k]) for k in ("head", "clothes") if better.get(k)}
                except (RuntimeError, ValueError, LookupError):
                    break
                if not better:
                    break
                said.update(better)
                file.unlink()
            if wrong:
                tell(f"{name}, {part}: {wrong}.")
                if part == "calm" and "shoulders" in wrong:  # They are cut off.
                    continue
                if part == "bare":  # Then the head is cut off the body.
                    (work / "bare.png").unlink(missing_ok=True)
                    (work / "bare.none").touch()
                    continue
                if part in ("body", "calm"):
                    (work / f"{part}.png").unlink(missing_ok=True)
                    return False
                (work / f"{part}.png").unlink(missing_ok=True)  # The stage takes the nearest other face.
        if not all((work / f"{part}.png").is_file() for part in ("shut", "talk")):
            return False
        draft, age = Path(temp) / "made", look.get("age")
        draft.mkdir()
        codes = [str(look.get(k, "#808080")) for k in ("top", "top2", "legs", "shoe", "skin")]
        clear = max(tint(c, 2) for c in codes) < 20 if back[0] == "blue" else all(int(c[3:5], 16) < (int(c[1:3], 16) + int(c[5:7], 16)) / 2 + 8 for c in codes)
        wear, extras = look.get("wear"), look.get("extras", [])
        worked(box, {"part": "finish", "file": str(work / "body.png"), "like": str(work / "drawn-body.png"), "bare": str(work / "bare.png") if (work / "bare.png").is_file() else None, "back": back[0], "behind": back[1], "clear": clear, "warm_hands": wear not in ("armor", "space") and tint(look.get("skin", "#ffc9a0"), 1) < 0,
                     "legs": wear in ("dress", "cardigan") or wear == "sport" and "cape" not in extras or age == "kid" and wear == "tee", **{k: [int(str(look.get(k, d))[n:n + 2], 16) for n in (1, 3, 5)] for k, d in (("skin", "#ffc9a0"), ("hair", "#5a2d1e"), ("top", "#18b3a6"), ("top2", "#0f8c86"))}, "to": str(draft), "body": lines["body"], "face": lines["face"], "size": size, "quality": 80,
                     "chin": 147 if age == "kid" else 160 if age == "old" else 152, "beard": "beard" in extras, "mask": "mask" in extras, "arms": wear in ("dress", "tee", "overalls", "apron") or wear == "sport" and "cape" not in extras,
                     "long": look.get("cut") in ("long", "ponytail", "braids", "bob", "afro"),
                     "warm": back[1] == "blue" and max(tint(look.get(k, "#5a2d1e"), 2) for k in ("skin", "hair")) < 30 and look.get("hat") != "party",
                     "arm": {"shoulder": ARM.get(look.get("build"), 92) * (0.9 if age == "kid" else 1), "hand": 78, "leg": LEG.get(look.get("build"), 42) * (0.9 if age == "kid" else 1)},
                     "faces": {f: str(work / f"{f}.png") for f in FEELINGS if (work / f"{f}.png").is_file()}}, temp)
        made = json.loads((draft / "puppet.json").read_text(encoding="utf-8"))
        (draft / "puppet.json").write_text(json.dumps({**made, "said": {k: said[k] for k in ("clothes", "head")}, "drawn": drawn_as, "back": back}), encoding="utf-8")
        worked(box, {"part": "store", "files": [str(work / f"{p}.png") for p in ("body", "bare", "calm") if (work / f"{p}.png").is_file()], "to": str(draft / "paintings")}, temp)
        to = Path(to)
        shutil.rmtree(to, ignore_errors=True)
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(draft, to)
    return True


def looks():
    """Everybody in stage/people.js."""
    text = (STAGE / "people.js").read_text(encoding="utf-8").partition("const WHO=")[2].rstrip().rstrip(";")
    text = re.sub(r"([{,]\s*)([a-z]\w*):", r'\1"\2":', text).replace("'", '"')
    return json.loads(re.sub(r",\s*\}", "}", re.sub(r":\.(\d)", r":0.\1", text)))


def main(out, raw, *names):
    """For whoever paints the ready ones: python -m spedicus.agent.puppets OUT_FOLDER FOLDER_FOR_THE_PAINTINGS [name ...]
    Several of these may run at once. Delete a painting to have only that one painted again."""
    box, known = SimpleNamespace(home=Path.home() / ".spedicus", stopping=threading.Event(), online=False, tell=lambda text: None, rest=lambda: None, card_room=lambda: None), looks()
    box.turns = [box.home / "addons" / f"painting{n}.turn" for n in ("", 2, 3)]
    for name in names or known:
        since, file = time.time(), plain(name).replace(" ", "_")
        try:
            fine = make(box, name, known[name], Path(out) / file, lambda text: ": " in text and "picture" not in text and print(text, flush=True), Path(raw) / file)
            print(f"{name}: {'done' if fine else 'FAILED'}, {time.time() - since:.0f} seconds", flush=True)
        except (addons.AddonError, paint.PaintError) as exc:
            print(f"{name}: FAILED, {exc}", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])