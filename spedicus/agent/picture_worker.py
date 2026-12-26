"""Work on pictures with an addon: python picture_worker.py ADDON_FOLDER JOB_FILE

The job is JSON with "do":
  "open":  {"file", "to", "most"}: make an upright PNG of a picture, for the enlarging program
  "close": {"file", "to", "wide", "high"}: bring what the program made to the size that was asked for
  "find":  {"files", "model", "names", "sure", "to"}: what is in each picture, and with "to" a copy with frames
  "cut":   {"file", "to", "back", "look"}: take a thing out of its plain blue or green background; see realistic.py
  "puppet": {"part": "body", "face" or "finish", ...}: make a person that can move out of paintings; see puppets.py
Prints JSON.
"""
import json
import sys
from pathlib import Path


def opened(file):
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = 200_000_000  # More than any camera makes. A harmful file can claim to be endless.
    picture = ImageOps.exif_transpose(Image.open(file))  # Phones store turned photos lying down.
    return picture.convert("RGBA" if picture.mode in ("RGBA", "LA", "PA") or "transparency" in picture.info else "RGB")


def gray(picture):
    """Its rough shades, to compare two pictures."""
    return list(picture.convert("RGB").convert("L").resize((16, 16)).tobytes())


def opening(job):
    picture = opened(job["file"])
    if max(picture.size) > job["most"]:
        return {"wide": picture.width, "high": picture.height, "large": True}
    picture.save(job["to"])
    return {"wide": picture.width, "high": picture.height, "large": False}


def closing(job):
    from PIL import Image
    made, before = opened(job["file"]), opened(job["before"])
    # With some drivers the program makes a black or garbled picture and says that all went well.
    off = [abs(a - b) for a, b in zip(gray(made), gray(before))]
    if sum(off) / len(off) > 25:
        return {"wrong": True}
    if made.size != (job["wide"], job["high"]):
        made = made.resize((job["wide"], job["high"]), Image.LANCZOS)
    if job["to"].lower().endswith((".jpg", ".jpeg")):
        made.convert("RGB").save(job["to"], quality=95, subsampling=0)
    else:
        made.save(job["to"])
    return {"wrong": False}


def frames(output, scale, sure):
    """From the numbers of a YOLOX model to [(which thing, how sure, left, top, right, bottom)]."""
    import numpy as np
    places, steps = [], []
    for step in (8, 16, 32):
        side = 640 // step
        down, across = np.mgrid[:side, :side]
        places.append(np.stack((across, down), 2).reshape(-1, 2))
        steps.append(np.full((side * side, 1), step))
    places, steps = np.concatenate(places), np.concatenate(steps)
    middle, size = (output[:, :2] + places) * steps, np.exp(output[:, 2:4]) * steps
    chances = output[:, 4:5] * output[:, 5:]
    kind, chance = chances.argmax(1), chances.max(1)
    corners = np.concatenate((middle - size / 2, middle + size / 2), 1) / scale
    found = []
    for n in sorted(np.flatnonzero(chance >= sure), key=lambda n: -chance[n]):
        a = corners[n]
        for other, _, *b in found:  # The same thing is found many times. The surest one stays.
            if other == kind[n]:
                both = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
                if both > 0.45 * ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - both):
                    break
        else:
            found.append((int(kind[n]), float(chance[n]), *map(float, a)))
    return found


def finding(job):
    import numpy as np
    import onnxruntime
    from PIL import Image, ImageDraw, ImageFont
    options = onnxruntime.SessionOptions()
    options.log_severity_level = 3
    model, results = onnxruntime.InferenceSession(job["model"], options, providers=["CPUExecutionProvider"]), []
    for file in job["files"]:
        try:
            picture = opened(file).convert("RGB")
        except Exception as exc:  # One broken file does not end the job.
            results.append({"file": file, "problem": str(exc)[:200]})
            continue
        scale = 640 / max(picture.size)
        small = picture.resize([max(1, round(n * scale)) for n in picture.size], Image.BILINEAR)
        sheet = Image.new("RGB", (640, 640), (114, 114, 114))
        sheet.paste(small)
        numbers = np.asarray(sheet, np.float32)[:, :, ::-1].transpose(2, 0, 1)[None]
        found = frames(model.run(None, {model.get_inputs()[0].name: numbers})[0][0], scale, job["sure"])
        results.append({"file": file, "found": [[job["names"][kind], round(chance, 2)] for kind, chance, *_ in found]})
        if job.get("to"):
            wanted, line = job.get("only"), max(2, max(picture.size) // 300)
            draw, font = ImageDraw.Draw(picture), ImageFont.load_default(max(12, max(picture.size) // 45))
            for kind, _, *corners in reversed(found):
                if wanted and job["names"][kind] not in wanted:
                    continue
                color = ["#ff4d4d", "#ffb020", "#33cc66", "#33bbff", "#b388ff", "#ff66c4"][kind % 6]
                draw.rectangle([min(max(0, c), picture.size[n % 2] - 1) for n, c in enumerate(corners)], outline=color, width=line)
                label = draw.textbbox((max(0, corners[0]) + line * 2, max(0, corners[1]) + line * 2), job["names"][kind], font)
                draw.rectangle((label[0] - line, label[1] - line, label[2] + line, label[3] + line), fill=color)
                draw.text((max(0, corners[0]) + line * 2, max(0, corners[1]) + line * 2), job["names"][kind], "black", font)
            picture.save(job["to"], quality=92)
    return results


def tidy(cut):
    """Without specks and smudges that hang in the air, and without the soft shadow that spreads away from the thing."""
    from PIL import Image, ImageChops, ImageFilter
    seen = cut.getchannel("A")
    solid = seen.point([0] * 200 + [255] * 56).filter(ImageFilter.MaxFilter(9))  # The thing and a little around it, for its hair.
    red, green, blue = cut.convert("RGB").split()
    light = ImageChops.lighter(ImageChops.lighter(red, green), blue).point([0] * 80 + [255] * 176)  # Glass is light, a shadow is not.
    seen = ImageChops.darker(seen, ImageChops.lighter(solid, light))
    small = seen.copy()
    small.thumbnail((160, 160), Image.BOX)
    wide, high = small.size
    there, parts = small.tobytes(), []
    left = {n for n, v in enumerate(there) if v > 12}
    while left:
        part, todo = [], [left.pop()]
        while todo:
            n = todo.pop()
            part.append(n)
            x, y = n % wide, n // wide
            for m in (b * wide + a for a in range(max(0, x - 1), min(wide, x + 2)) for b in range(max(0, y - 1), min(high, y + 2))):
                if m in left:
                    left.remove(m)
                    todo.append(m)
        parts.append(part)
    if not parts:
        return cut
    weights = [sum(there[n] for n in part) for part in parts]
    keep = bytearray(wide * high)
    for part, weight in zip(parts, weights):
        if weight == max(weights) or weight > max(weights) * 0.004 and weight / len(part) > 110:  # Raindrops stay, dust and smudges go.
            for n in part:
                keep[n] = 255
    mask = Image.frombytes("L", (wide, high), bytes(keep)).filter(ImageFilter.MaxFilter(3)).resize(cut.size, Image.BILINEAR)
    cut.putalpha(ImageChops.darker(seen, mask))
    return cut.crop(cut.getchannel("A").point([0] * 40 + [255] * 216).getbbox())


def cutting(job):
    """A thing without the plain blue or green behind it: small, close around it, and with nothing of that color on its edges."""
    from PIL import Image, ImageChops
    picture = opened(job["file"]).convert("RGB")
    red, green, blue = picture.split()
    # How much of the background's color there is: how far it is above both others.
    main, others = (green, ImageChops.lighter(red, blue)) if job["back"] == "green" else (blue, ImageChops.lighter(red, green))
    over = ImageChops.subtract(main, others)
    wide, high = picture.size
    edge = sorted(over.crop(b).resize((40, 1)).tobytes()[n] for b in ((0, 0, wide, 12), (0, high - 12, wide, high)) for n in range(40))
    usual = edge[len(edge) // 2]
    if usual < 40 or edge[8] < usual * 0.45:
        return {"left": 1}  # That is no plain background.
    low, top = usual * 0.5, usual * 0.82
    seen = over.point([round(255 * min(1, max(0, (top - v) / (top - low)))) for v in range(256)])
    main = ImageChops.darker(main, others)  # What shines onto the thing goes as well.
    clean = Image.merge("RGB", (red, main, blue) if job["back"] == "green" else (red, green, main))
    clean.putalpha(seen)
    frame = seen.point([0] * 60 + [255] * 196).getbbox()
    if not frame:
        return {"left": 0}
    left = sum(seen.resize((64, 64)).tobytes()) / 255 / 4096
    clean = clean.crop(frame)
    clean = tidy(clean)
    clean.thumbnail((512, 512), Image.LANCZOS)
    clean.save(job["to"], quality=84, method=4)
    if job.get("look"):
        sheet = Image.new("RGB", (448, 448), "white")
        small = clean.copy()
        small.thumbnail((410, 410), Image.LANCZOS)
        sheet.paste(small, ((448 - small.width) // 2, (448 - small.height) // 2), small)
        sheet.save(job["look"], quality=90)
    return {"left": left}


def puppet(job):
    """The parts of a painted person. "body" and "face" say whether a painting is good, "finish" cuts all of them out, puts them in line and saves them."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageMath, ImageStat
    if job["part"] == "store":  # Small enough to keep, for a later change of the looks.
        Path(job["to"]).mkdir(parents=True, exist_ok=True)
        for file in map(Path, job["files"]):
            Image.open(file).convert("RGB").save(Path(job["to"]) / f"{file.stem}.jpg", quality=88, subsampling=0)
        return {}
    green, side = job["back"] == "green", 1024  # Which background it is. The body and the faces may have different ones.

    def behind(picture, there, fine=64):
        """The background alone, also where somebody stands before it: it is not equally bright everywhere."""
        small, free = picture.resize((fine, fine), Image.BOX), there.resize((fine, fine), Image.BOX).point([255] * 3 + [0] * 253).filter(ImageFilter.MinFilter(3))
        only = Image.composite(small, Image.new("RGB", (fine, fine)), free)
        filled = None
        for wide in (12, 5, 2) if fine == 64 else (12, 5, 2, 0.4) if fine == 256 else (6, 2, 0.7):  # Far from the free places the wide look counts, near them the close one.
            much = free.filter(ImageFilter.GaussianBlur(wide))
            now = Image.merge("RGB", [ImageMath.lambda_eval(lambda a: a["convert"](a["min"](a["v"] * 255 / a["max"](a["much"], 1), 255), "L"), v=v.filter(ImageFilter.GaussianBlur(wide)), much=much) for v in only.split()])
            filled = Image.composite(now, filled, much.point([min(255, v * 4) if v > 20 else 0 for v in range(256)])) if filled else now
        return filled.resize((side, side), Image.NEAREST if fine == 256 else Image.BICUBIC)

    def seen(picture, surely=None):
        """Where somebody is, 0 to 255, or None if the background is not plain. surely: where a drawing shows somebody, which counts when the colors are nearly the same, as with dark blue shoes before blue."""
        red, middle, blue = picture.split()
        main, others = (middle, ImageChops.lighter(red, blue)) if green else (blue, ImageChops.lighter(red, middle))
        over = ImageChops.subtract(main, others)
        # A shadow on the floor has less of the color, but it is as pure.
        pure = ImageMath.lambda_eval(lambda a: a["convert"](a["over"] * 255 / (a["main"] + 1), "L"), over=over, main=main)
        frame = [n for b in ((0, 0, side, 10), (0, 0, 10, side), (side - 10, 0, side, side), (0, side - 10, side, side)) for n in over.crop(b).resize((40, 1) if b[2] - b[0] > 10 else (1, 40), Image.BOX).tobytes()]
        clean = [n for b in ((0, 0, side, 10), (0, 0, 10, side), (side - 10, 0, side, side)) for n in pure.crop(b).resize((40, 1) if b[2] - b[0] > 10 else (1, 40), Image.BOX).tobytes()]
        usual, purely = sorted(frame)[80], sorted(clean)[60]
        if usual < 40 or sorted(frame)[24] < usual * 0.4:
            return None
        there = over.point([round(255 * min(1, max(0, (usual * 0.8 - v) / (usual * 0.3)))) for v in range(256)])
        for _ in range(3):  # How far from the background that would be there. In colored light somebody is still darker or paler than that.
            red, middle, blue = ImageChops.difference(picture, behind(picture, there)).split()
            off = ImageChops.add(ImageChops.add(red, middle), blue)
            there = off.point([round(255 * min(1, max(0, (v - 55) / 40))) for v in range(256)])
        if surely:
            weak = ImageChops.darker(off.point([round(255 * min(1, max(0, (v - 20) / 20))) for v in range(256)]), surely.filter(ImageFilter.MinFilter(15)))
            weak = weak.filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(7))
            there = ImageChops.lighter(there, weak)
        shade = pure.point([round(255 * min(1, max(0, (purely * 0.9 - v) / (purely * 0.2)))) for v in range(256)])
        shade = ImageChops.lighter(shade, over.point([255 if v < usual * 0.5 else 0 for v in range(256)]))
        shade.paste(255, (0, 0, side, int(side * 0.88)))
        if surely:
            shade = ImageChops.lighter(shade, weak)
        there = ImageChops.darker(there, shade)
        # What is open to the outside is background. A hole inside is one only if it is large; otherwise it is a shiny place.
        small = there.resize((512, 512), Image.BOX).point([0] * 128 + [255] * 128)
        ImageDraw.floodfill(small, (0, 0), 128)
        for corner in ((511, 0), (0, 511), (511, 511)):
            if small.getpixel(corner) == 0:
                ImageDraw.floodfill(small, corner, 128)
        holes = small.point([255 if v == 0 else 0 for v in range(256)]).filter(ImageFilter.MinFilter(13)).filter(ImageFilter.MaxFilter(17))
        inner = ImageChops.subtract(small.point([255 if v != 128 else 0 for v in range(256)]).filter(ImageFilter.MinFilter(3)), holes).resize((side, side), Image.BILINEAR)
        there = hanging(ImageChops.lighter(there, inner))
        thin = off.point([round(255 * min(1, max(0, (v - 60) / 90))) for v in range(256)])  # How much of a dot at the edge is not background.
        core = there.point([0] * 128 + [255] * 128).filter(ImageFilter.MinFilter(7)).filter(ImageFilter.GaussianBlur(1))
        return ImageChops.lighter(core, ImageChops.darker(ImageChops.darker(thin, shade), there.point([0] * 20 + [255] * 236).filter(ImageFilter.MaxFilter(3))))

    def hanging(there):
        """Only what hangs together, without dust."""
        small = there.resize((256, 256), Image.BOX).point([0] * 90 + [255] * 166)
        best = None
        for start in [(128, y) for y in range(40, 230, 12)]:
            if small.getpixel(start) == 255:
                ImageDraw.floodfill(small, start, 128)
                size = small.histogram()[128]
                if not best or size > best[0]:
                    best = size, small.point([255 if v == 128 else 0 for v in range(256)])
                small = small.point([1 if v == 128 else v for v in range(256)])
        if not best:
            return there
        return ImageChops.darker(there, best[1].filter(ImageFilter.MaxFilter(5)).resize((side, side), Image.BILINEAR))

    def alike(a, b):
        """How much of two shapes is common, 0 to 1."""
        a, b = (m.resize((256, 256), Image.BOX).point([0] * 128 + [255] * 128) for m in (a, b))
        return ImageChops.darker(a, b).histogram()[255] / max(1, ImageChops.lighter(a, b).histogram()[255])

    def cleaned(picture, there, inside, like=None):
        """Without the background's color on the edges, and with inside not anywhere."""
        ground = behind(picture, there)  # What shines through at the edges is taken out of the mixture first.
        mixed = [ImageMath.lambda_eval(lambda a: a["convert"](a["min"](a["max"]((a["v"] * 255 - (255 - a["there"]) * a["g"]) / a["max"](a["there"], 60), 0), 255), "L"), v=v, g=g, there=there) for v, g in zip(picture.split(), ground.split())]
        picture = Image.merge("RGB", mixed)
        red, middle, blue = mixed
        if inside == "skin":  # Skin and hair are never bluer than they are green. This takes the blue light out of the shadows.
            blue = ImageChops.darker(blue, middle.point([min(255, round(v * 1.02) + 2) for v in range(256)]))
        fixed = Image.merge("RGB", (red, ImageChops.darker(middle, ImageChops.lighter(red, blue)), blue) if green else (red, middle, ImageChops.darker(blue, ImageChops.lighter(red, middle))))
        if like:  # The drawing says what is one piece of clothing. Where a piece has more of the background's color than it mostly has, that is light from there.
            n = 1 if green else 2
            two = [k for k in range(3) if k != n]
            now = list(mixed)
            share = lambda k: ImageMath.lambda_eval(lambda a: a["convert"](a["min"](a["v"] * 200 / (a["x"] + a["y"] + 1), 255), "L"), v=now[n], x=now[two[0]], y=now[two[1]])
            much, sure = share(0), there.point([0] * 250 + [255] * 6).filter(ImageFilter.MinFilter(9))
            usual, none, gray = Image.new("L", (side, side), 100), Image.new("L", (side, side), 0), Image.new("L", (side, side), 0)
            for k in range(like.getextrema()[1] + 1):
                one = like.point([255 if v == k else 0 for v in range(256)])
                counts = much.histogram(ImageChops.darker(one, sure))
                rest, at = sum(counts) * 0.3, 0
                while rest > counts[at] and at < 255:
                    rest, at = rest - counts[at], at + 1
                tone = kinds[k]  # Never much less of it than in the drawing.
                if max(tone) - min(tone) < 16 and min(tone) > 170:
                    gray.paste(255, (0, 0), one)
                if tone[n] <= (tone[two[0]] + tone[two[1]]) / 2 + 12:
                    none.paste(255, (0, 0), one)
                usual.paste(max(at, min(110, round(184 * tone[n] / max(1, tone[two[0]] + tone[two[1]])))) if sum(counts) > 200 else 100, (0, 0), one)
            usual = usual.filter(ImageFilter.GaussianBlur(3))
            bound = lambda k: ImageMath.lambda_eval(lambda a: a["convert"](a["min"]((a["x"] + a["y"]) * a["u"] * k / 20000, 255), "L"), x=now[two[0]], y=now[two[1]], u=usual)
            most, least = bound(106), bound(94)
            rest = ImageChops.subtract(now[n], most).filter(ImageFilter.MedianFilter(5)).resize((side // 4, side // 4), Image.BOX).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(2)).resize((side, side), Image.BILINEAR)
            now[n] = Image.composite(ImageChops.subtract(now[n], rest), ImageChops.lighter(least, ImageChops.darker(most, now[n])), sure.filter(ImageFilter.GaussianBlur(1.5)))
            if green:
                now[n].paste(ImageMath.lambda_eval(lambda a: a["convert"](a["min"](a["v"], (a["x"] + a["y"]) * 51 / 100), "L"), v=now[n], x=now[two[0]], y=now[two[1]]), (0, 0), none)
            whole = Image.merge("RGB", now)  # White clothes have no color of their own, whatever shines on them.
            hue = ImageChops.subtract(now[0], now[2]).point([255] * 26 + [0] * 230)
            whole.paste(Image.blend(whole, whole.convert("L").convert("RGB"), 0.85), (0, 0), ImageChops.darker(gray.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.MinFilter(17)), ImageChops.darker(hue, whole.convert("L").point([0] * 84 + [255] * 172))).filter(ImageFilter.GaussianBlur(3)))
            now = list(whole.split())
            if inside:  # Where nothing has that color it is a reflection, as in a belt buckle.
                high = ImageChops.lighter(now[two[0]], now[two[1]])
                now[n].paste(high, (0, 0), ImageChops.subtract(now[n], high).point([255 if v > (22 if green else 75) else 0 for v in range(256)]).filter(ImageFilter.MaxFilter(3)))
            return Image.merge("RGB", now)
        if not inside:
            fixed.paste(picture, (0, 0), there.point([0] * 250 + [255] * 6).filter(ImageFilter.MinFilter(13)).filter(ImageFilter.GaussianBlur(3)))
        return fixed

    def rimless(picture, there):
        """The outermost dots get the color of those further in: no rim of the background, neither its light nor its shadow."""
        inner = there.point([0] * 250 + [255] * 6).filter(ImageFilter.MinFilter(7))
        return Image.composite(picture, behind(picture, ImageChops.invert(inner), 512), inner.filter(ImageFilter.GaussianBlur(1)))

    def rows(mask, y, more=110):
        """The stretches of a row where somebody is."""
        line, found, since = mask.crop((0, int(y), mask.width, int(y) + 1)).tobytes(), [], None
        for x, v in enumerate((*line, 0)):
            if v > more and since is None:
                since = x
            elif v <= more and since is not None:
                if x - since > 3:
                    found.append((since, x))
                since = None
        return found

    def nearer(picture, one, other):
        """Where the color is more like one than like the other, whatever the light."""
        (r, g, b), (x, y, z) = ([int(v * 1000 / max(1, sum(c))) for v in c] for c in (one, other))
        if abs(r - x) + abs(b - z) < 24:
            return Image.new("L", picture.size, 255)
        red, middle, blue = picture.split()
        return ImageMath.lambda_eval(lambda a: a["convert"](255 * (abs(a["r"] * 1000 / (a["r"] + a["g"] + a["b"] + 1) - r) + abs(a["b"] * 1000 / (a["r"] + a["g"] + a["b"] + 1) - b)
                                                                   < abs(a["r"] * 1000 / (a["r"] + a["g"] + a["b"] + 1) - x) + abs(a["b"] * 1000 / (a["r"] + a["g"] + a["b"] + 1) - z)), "L"), r=red, g=middle, b=blue)

    def skinned(picture, box, wide=1.0, color=None):
        """Where the color is like that of the skin in this box."""
        r, g, b = (max(1, int(v)) for v in color or ImageStat.Stat(picture.crop(box)).median)
        total = r + g + b
        red, middle, blue = picture.split()
        return ImageMath.lambda_eval(lambda a: a["convert"](255 * ((abs(a["r"] * 1000 / (a["r"] + a["g"] + a["b"] + 1) - 1000 * r // total) + abs(a["b"] * 1000 / (a["r"] + a["g"] + a["b"] + 1) - 1000 * b // total) < int(95 * wide))
                                                                   * (a["r"] + a["g"] + a["b"] > int(total * 0.38))), "L"), r=red, g=middle, b=blue)

    def shifted(a, b, box):
        """How far b must move to lie on a, judged in this box."""
        at, best = (0, 0), None
        for step, reach in ((4, 3), (1, 4)):
            tried = {}
            one = a.crop(box).resize(((box[2] - box[0]) // step, (box[3] - box[1]) // step), Image.BOX)
            for x in range(at[0] - reach * step, at[0] + reach * step + 1, step):
                for y in range(at[1] - reach * step, at[1] + reach * step + 1, step):
                    two = b.crop((box[0] - x, box[1] - y, box[2] - x, box[3] - y)).resize(one.size, Image.BOX)
                    tried[x, y] = ImageStat.Stat(ImageChops.difference(one, two)).mean[0]
            at = min(tried, key=tried.get)
            best = tried[at]
        return at, best

    picture = opened(job["file"]).convert("RGB")
    if picture.size != (side, side):
        picture = picture.resize((side, side), Image.LANCZOS)
    there = seen(picture)
    if there is None:
        return {"wrong": "the background is not plain"}
    if job["part"] == "bare":  # The empty clothes: below the neck the same shape, above it nothing.
        shape, line = seen(opened(job["like"]).convert("RGB").resize((side, side), Image.LANCZOS)), int(job["neck"])
        a, b = (m.point([0] * 110 + [255] * 146).getbbox() for m in (there, shape))
        if a[2] - a[0] < (b[2] - b[0]) * 0.93:
            return {"wrong": "the arms are not stretched out", "same": 0}
        same = alike(there.crop((0, line, side, line + side // 2)), shape.crop((0, line, side, line + side // 2)))
        above = there.crop((0, 0, side, line - side // 8)).histogram()
        if sum(above[128:]) > side * side * 0.003:
            return {"wrong": "the head is still there", "same": same - 0.5}
        return {"same": same} if same > job["least"] else {"wrong": f"it does not keep to its shape ({same:.2f})", "same": same}
    if job["part"] in ("body", "face"):
        other = opened(job["like"]).convert("RGB").resize((side, side), Image.LANCZOS)
        shape = seen(other)
        if shape is None:
            return {"wrong": "nothing to compare with"}
        same = alike(there, shape)
        if job["part"] == "body":
            a, b = there.point([0] * 110 + [255] * 146).getbbox(), shape.point([0] * 110 + [255] * 146).getbbox()
            if a[2] - a[0] < (b[2] - b[0]) * 0.86 or abs((a[0] + a[2]) - (b[0] + b[2])) > 90:
                return {"wrong": "the arms are not stretched out", "same": same}
        elif job.get("calm"):
            top = shape.point([0] * 110 + [255] * 146).getbbox()
            box = top[0], top[1], top[2], (top[1] + int(job["eyes"])) // 2
            _, off = shifted(other.convert("L"), picture.convert("L"), box)
            if off > 26:
                return {"wrong": f"the head is another one ({off:.0f})", "same": same}
            if not job["shut"]:  # Now and then somebody has only white in the eyes.
                for x in job["at"]:
                    a, y = job["wide"], job["eyes"]
                    dark = [sorted(p.convert("L").crop((int(x - a), int(y - a * 0.7), int(x + a), int(y + a))).resize((30, 26), Image.BOX).tobytes())[24] for p in (other, picture)]
                    if dark[1] > dark[0] + 38:
                        return {"wrong": "an eye has no pupil", "same": same - 0.3}
        elif job.get("slim"):  # A neck, not a bust with shoulders.
            line = [r[1] - r[0] for y in range(int(job["slim"][1]), int(job["slim"][1]) + 120, 20) for r in rows(there, min(side - 1, y)) if r[0] < job["slim"][0] < r[1]]
            if line and max(line) > job["slim"][2]:
                return {"wrong": "it has shoulders", "same": same - 0.1}
        return {"same": same} if same > job["least"] else {"wrong": f"it does not keep to its shape ({same:.2f})", "same": same}

    # ---- the body: one painting has a head, and one only empty clothes ----
    drawn, size, to = job["body"], job["size"], Path(job["to"])
    place = lambda x, y: (drawn["x"] + x * drawn["scale"], drawn["y"] + y * drawn["scale"])
    unit, middle = drawn["scale"], drawn["x"]
    trunk = [r for y in range(int(place(0, -385)[1]), int(place(0, -300)[1]), 6) for r in rows(there, y) if r[0] < middle < r[1]]
    if trunk:  # Not everybody is painted right in the middle.
        middle += min(30, max(-30, sorted(sum(r) / 2 for r in trunk)[len(trunk) // 2] - middle))
    legal = range(int(place(0, -585)[1]), int(place(0, -478)[1]))
    width = {y: max((r[1] - r[0] for r in rows(there, y) if r[0] < middle < r[1]), default=side) for y in legal}
    neck = min(legal, key=lambda y: (width[y], abs(y - place(0, -500)[1])))
    left = int(middle - 130 * unit)

    def clothless(clean, one, trunk):
        """Where the color is more that of the skin than that of any of the clothes."""
        found = nearer(clean, one, trunk)
        for color in ((128, 128, 128), job.get("top"), job.get("top2")):
            found = ImageChops.darker(found, nearer(clean, one, color)) if color else found
        return found

    def throat(clean, empty=None):
        """How far down the bare neck, or the beard, goes in each column from left on."""
        trunk = ImageStat.Stat(clean.crop(tuple(int(v) for v in (middle - 60 * unit, neck + 120 * unit, middle + 60 * unit, neck + 200 * unit)))).median
        at = tuple(int(v) for v in (middle - 18 * unit, neck - 16 * unit, middle + 18 * unit, neck + 4 * unit))
        naked = ImageStat.Stat(clean.crop(at)).median
        naked = ImageChops.darker(skinned(clean, at, 1.4), clothless(clean, naked, trunk)).filter(ImageFilter.MedianFilter(5))
        if empty:  # What looks the same without a head is no neck, whatever its color.
            red, middle_, blue = ImageChops.difference(clean, empty).filter(ImageFilter.GaussianBlur(2)).split()
            naked = ImageChops.darker(naked, ImageChops.add(ImageChops.add(red, middle_), blue).point([0] * 45 + [255] * 211))
        pen = ImageDraw.Draw(naked)
        pen.rectangle(at, fill=255)
        pen.rectangle((0, 0, middle - 105 * unit, side), fill=0)
        pen.rectangle((middle + 105 * unit, 0, side, side), fill=0)
        pen.rectangle((0, neck + 160 * unit, side, side), fill=0)
        ImageDraw.floodfill(naked, (int(middle), int(neck - 6 * unit)), 128)
        naked, found = naked.point([255 if v == 128 else 0 for v in range(256)]), []
        for x in range(left, int(middle + 130 * unit)):
            line = naked.crop((x, 0, x + 1, side)).getbbox()
            found.append(line[3] if line else 0)
        return [sorted(found[max(0, n - 4):n + 5])[len(found[max(0, n - 4):n + 5]) // 2] for n in range(len(found))]

    def headless():
        """Where the clothes, the hands and the legs are, without the head and the neck."""
        off = Image.new("L", (side, side), 255)
        pen = ImageDraw.Draw(off)
        pen.rectangle((0, 0, side, neck - 34 * unit), fill=0)
        for n, y in enumerate(throat(cleaned(picture, there, True))):
            if y > neck - 34 * unit:
                pen.line((left + n, 0, left + n, min(y + 3, neck + 60 * unit)), fill=0)
        clean = cleaned(picture, there, True)  # What is left of the chin beside the neck.
        at = tuple(int(v) for v in (middle - 18 * unit, neck - 16 * unit, middle + 18 * unit, neck + 4 * unit))
        one = ImageStat.Stat(clean.crop(at)).median
        trunk = ImageStat.Stat(clean.crop(tuple(int(v) for v in (middle - 60 * unit, neck + 120 * unit, middle + 60 * unit, neck + 200 * unit)))).median
        left_ = clothless(clean, one, trunk).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(7))
        pen = ImageDraw.Draw(left_)
        pen.rectangle((0, neck + 26 * unit, side, side), fill=0)
        pen.rectangle((0, 0, middle - 120 * unit, side), fill=0)
        pen.rectangle((middle + 120 * unit, 0, side, side), fill=0)
        off = ImageChops.subtract(off, left_)
        return hanging(ImageChops.darker(there, off.filter(ImageFilter.MedianFilter(9)).filter(ImageFilter.GaussianBlur(1))))
    if job["part"] == "headless":  # The same painting without its head, as an example for the empty clothes.
        Image.composite(picture, behind(picture, there), headless()).save(to)
        return {}
    # How large the head was painted, by its widest place.
    meant = opened(job["like"]).convert("RGB").resize((side, side), Image.LANCZOS)
    shape = seen(meant)
    # The pieces of the clothes: the flat colors of the drawing, a little wider than there.
    meant = behind(meant, ImageChops.invert(shape.filter(ImageFilter.MinFilter(5))), 256).quantize(24, Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    kinds = [tuple(meant.getpalette()[k * 3:k * 3 + 3]) for k in range(24)]
    meant = Image.frombytes("L", (side, side), meant.tobytes())
    broad = [max(r[1] - r[0] for y in range(int(place(0, -700)[1]), int(place(0, -585)[1]), 4) for r in rows(m, y) if r[0] < middle < r[1]) for m in (there, shape)]
    size *= min(1.04, max(0.8, broad[0] / broad[1]))
    empty = opened(job["bare"]).convert("RGB") if job["bare"] else picture
    empty = empty if empty.size == (side, side) else empty.resize((side, side), Image.LANCZOS)
    hollow = seen(empty, shape) if job["bare"] else headless()
    if hollow is None:
        return {"wrong": "the background is not plain"}
    hollow = hollow.filter(ImageFilter.MedianFilter(5))
    body, whole_one = (rimless(c, m) for c, m in zip((cleaned(empty, hollow, job["clear"], meant), cleaned(picture, there, job["clear"], meant)), (hollow, there)))
    # What the empty clothes do not have below the neck, a chest or a shirt, comes from the other painting.
    chest = Image.new("L", (side, side), 0)
    ImageDraw.Draw(chest).rectangle((middle - 85 * unit, neck + 6 * unit, middle + 85 * unit, neck + 230 * unit), fill=255)
    chest = ImageChops.darker(ImageChops.darker(chest, there), ImageChops.invert(hollow)).point([0] * 90 + [255] * 166).filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.5))
    chest = ImageChops.darker(chest, there)
    body.paste(whole_one, (0, 0), chest)
    # The front of the collar is what lies below the neck, or below the beard, in the painting with the head. The stage lays it over the neck.
    trunk = ImageStat.Stat(body.crop(tuple(int(v) for v in (middle - 60 * unit, neck + 120 * unit, middle + 60 * unit, neck + 200 * unit)))).median
    front, lowest = Image.new("L", (side, side), 0), throat(whole_one, body if job["bare"] else None)
    pen = ImageDraw.Draw(front)
    for n, y in enumerate(lowest):
        pen.line((left + n, max(y, neck - 75 * unit), left + n, neck + 230 * unit), fill=255)
    front = ImageChops.darker(front.filter(ImageFilter.GaussianBlur(1.2)), ImageChops.darker(hollow, ImageChops.invert(chest)))
    there = hanging(ImageChops.lighter(hollow, chest))
    solid = there.point([0] * 110 + [255] * 146)
    frame = solid.getbbox()
    mixed = lambda a, b, k: a + (b - a) * k
    down = lambda y: mixed(place(0, -450)[1], frame[3], (y + 450) / 464)
    points = {"neck": [middle, neck + 10 * unit]}
    arm, joints = job["arm"], {}
    for n, d in enumerate((-1, 1)):
        tip = frame[0] if d < 0 else frame[2]

        def high(x):
            line = solid.crop((int(x), int(place(0, -540)[1]), int(x) + 1, int(place(0, -350)[1]))).tobytes()
            runs, since = [], None
            for y, v in enumerate((*line, 0)):
                if v and since is None:
                    since = y
                elif not v and since is not None:
                    runs.append((y - since, (y + since) / 2))
                    since = None
            return place(0, -540)[1] + (max(runs)[1] if runs else 90 * unit)
        shoulder = middle + d * arm["shoulder"] * unit
        wrist = tip - d * arm["hand"] * unit
        elbow = (shoulder + wrist) / 2
        joints[n] = {"elbows": (elbow, high(elbow)), "wrists": (wrist, high(wrist))}
        joints[n]["shoulders"] = (shoulder, min(max(high(shoulder + d * 60 * unit), place(0, -510)[1]), place(0, -425)[1]))
        spots = {}
        for part, y in (("knees", -140), ("ankles", -44)):
            runs = [r for r in rows(solid, down(y)) if r[1] - r[0] > 12]
            x = middle + d * arm["leg"] * unit * (1 if part == "knees" else 1.12)
            if len(runs) == 2 and runs[0][1] < middle + 30 < runs[1][1] + 30:
                x = sum(runs[n]) / 2
            spots[part] = (x, down(y))
        joints[n].update(spots, hips=((middle + d * arm["leg"] * unit + spots["knees"][0]) / 2, down(-244)))
    whole = 768 / (frame[3] - place(0, -800)[1])
    crop = max(0, frame[0] - 6), max(0, frame[1] - 6), min(side, frame[2] + 6), min(side, frame[3] + 6)
    small = lambda p: [round((p[0] - crop[0]) * whole, 1), round((p[1] - crop[1]) * whole, 1)]
    made = {"neck": small(points["neck"]), **{k: [small(joints[0][k]), small(joints[1][k])] for k in ("shoulders", "elbows", "wrists", "hips", "knees", "ankles")},
            "size": [round((crop[2] - crop[0]) * whole), round((crop[3] - crop[1]) * whole)]}

    # ---- the faces ----
    green = job["behind"] == "green"
    drawn = job["face"]
    zoom = drawn["scale"]
    spot = lambda x, y: (drawn["x"] + x * zoom, drawn["y"] + y * zoom)
    faces = {name: opened(file).convert("RGB") for name, file in job["faces"].items()}
    faces = {name: f if f.size == (side, side) else f.resize((side, side), Image.LANCZOS) for name, f in faces.items()}
    calm, masks, moved = faces["calm"], {}, {}
    calmly = seen(calm)
    bound = calmly.point([0] * 110 + [255] * 146).getbbox()
    box = bound[0], bound[1], bound[2], int(bound[1] * 0.4 + spot(0, 6)[1] * 0.6)
    for name, face in faces.items():
        if name != "calm":
            (x, y), _ = shifted(calm.convert("L"), face.convert("L"), box)
            moved[name] = [x, y]
            if x or y:
                ground = Image.new("RGB", (side, side), face.getpixel((4, 4)))
                ground.paste(face, (x, y))
                faces[name] = face = ground
        masks[name] = seen(face) or calmly

    def center(name, wanted, reach):
        """Where a face differs from the calm one, near the place that it has in the drawing."""
        x, y = spot(*wanted)
        area = [int(v) for v in (x - reach * zoom, y - reach * zoom, x + reach * zoom, y + reach * zoom)]
        off = ImageChops.difference(calm.convert("L").crop(area), faces[name].convert("L").crop(area)).filter(ImageFilter.GaussianBlur(5))
        off = off.point([0] * 16 + list(range(240))).resize((48, 48), Image.BOX)
        values = off.tobytes()
        total = sum(values)
        if total < 48 * 48 * 1.5:
            return None
        return [area[0] + (sum(v * (n % 48 + 0.5) for n, v in enumerate(values)) / total) * (area[2] - area[0]) / 48, area[1] + (sum(v * (n // 48 + 0.5) for n, v in enumerate(values)) / total) * (area[3] - area[1]) / 48]
    eyes = [center("shut", (d * 56, 6), 34) for d in (-1, 1)]
    wide = [center("shut", (d * 56, -14), 54) for d in (-1, 1)]  # With a high hat or a big beard they are painted higher than drawn.
    if all(wide):
        eyes = [center("shut", ((e[0] - drawn["x"]) / zoom, (e[1] - drawn["y"]) / zoom), 34) or old for e, old in zip(wide, eyes)]
    if not eyes[0] or not eyes[1] or abs(eyes[0][1] - eyes[1][1]) > 14 * zoom:
        known = eyes[0] or eyes[1]
        eyes = [[spot(d * 56, 6)[0], known[1] if known else spot(0, 6)[1]] for d in (-1, 1)]
    gray, a = calm.convert("L"), 15 * zoom
    for e in eyes:  # The pupil is the darkest there.
        part = gray.crop((int(e[0] - a), int(e[1] - a), int(e[0] + a), int(e[1] + a))).filter(ImageFilter.GaussianBlur(3)).resize((30, 30), Image.BOX).tobytes()
        dark = sorted(range(900), key=part.__getitem__)[:110]
        e[:] = int(e[0] - a) + (sum(n % 30 for n in dark) / 110 + 0.5) * a / 15, (int(e[1] - a) + (sum(n // 30 for n in dark) / 110 + 0.5) * a / 15 + e[1]) / 2
    mouth = center("talk", (0, 97), 36) or list(spot(0, 97))
    eye = (eyes[0][1] + eyes[1][1]) / 2
    under = (mouth[1] + (mouth[1] - eye) * 0.62 + spot(0, job["chin"])[1]) / 2
    scale = unit * size / zoom  # Of the large paintings: how much smaller the head is on the body.
    half = 58 * zoom
    necks = [min(r[1] - mouth[0], mouth[0] - r[0]) for y in range(int(under + 6 * zoom), int(min(under + 44 * zoom, bound[3] - 8)), 4) for r in rows(calmly, y) if r[0] < mouth[0] < r[1]]
    length = 46 * zoom  # The rest of the neck is behind the collar.
    ground = min(under + length, calmly.point([0] * 110 + [255] * 146).getbbox()[3] - 6)
    if job["beard"]:
        ground = max(ground, min(under + 30 * zoom, bound[3] - 6))
    line = [r for r in rows(calmly, min(under + 24 * zoom, bound[3] - 8)) if r[0] < mouth[0] < r[1]] or [(mouth[0] - half, mouth[0] + half)]
    reach = min(104 * zoom, max(36 * zoom, min(necks, default=half) + 7 * zoom))  # As slim as it is at its slimmest: below that there may be shoulders.
    stem = [max(line[0][0], mouth[0] - reach), min(line[0][1], mouth[0] + reach)]
    around = int(mouth[0] - 12 * zoom), int(under + 10 * zoom), int(mouth[0] + 12 * zoom), int(min(under + 26 * zoom, bound[3] - 8))
    parts = {}
    for name, face in faces.items():
        off = Image.new("L", (side, side), 0)
        if not job["beard"]:
            pen = ImageDraw.Draw(off)
            for x in range(side):  # The neck ends round, below its middle.
                k = (x - (stem[0] + stem[1]) / 2) / ((stem[1] - stem[0]) / 2)
                if abs(k) <= 1:
                    pen.line((x, ground - (1 - (1 - k * k) ** 0.5) * 16 * zoom, x, side), fill=255)
            rest = ImageChops.darker(skinned(face, around, 1.2), nearer(face, ImageStat.Stat(face.crop(around)).median, job.get("hair") or (128, 128, 128))).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(13)) if job["long"] else Image.new("L", (side, side), 255)
            pen = ImageDraw.Draw(rest)
            pen.rectangle((0, 0, side, ground - 16 * zoom if job["long"] else under + 4 * zoom), fill=0)
            pen.rectangle((stem[0], 0, stem[1], side), fill=0)
            if not job["long"]:  # From the jaw it gets slimmer little by little.
                pen.polygon([(stem[0] - 34 * zoom, under), (stem[1] + 34 * zoom, under), (stem[1], under + 40 * zoom), (stem[0], under + 40 * zoom)], fill=0)
            off = ImageChops.lighter(off, rest)
            off = off.filter(ImageFilter.GaussianBlur(1.5))
            if job["long"]:  # Below the cut only that stays which comes down from above beside the neck, which is hair.
                line_y, small = int(ground - 16 * zoom) // 4, ImageChops.subtract(masks[name], off).resize((256, 256), Image.BOX).point([0] * 60 + [255] * 196)
                pen = ImageDraw.Draw(small)
                pen.rectangle((0, 0, 256, line_y - 2), fill=0)
                pen.rectangle((stem[0] // 4 - 1, 0, stem[1] // 4 + 1, 256), fill=0)
                for x in range(256):
                    if small.getpixel((x, min(255, line_y))) == 255:
                        ImageDraw.floodfill(small, (x, min(255, line_y)), 128)
                off = ImageChops.lighter(off, small.point([255 if v == 255 else 0 for v in range(256)]).filter(ImageFilter.MaxFilter(3)).resize((side, side), Image.BILINEAR))
        there_ = masks[name]
        off = off.filter(ImageFilter.MedianFilter(9)) if job["long"] else off
        masks[name] = hanging(ImageChops.subtract(there_, off))
        parts[name] = rimless(cleaned(face, there_, "skin" if job["warm"] else green), there_)
        parts[name].putalpha(masks[name])
    every = [masks[n].point([0] * 60 + [255] * 196).getbbox() for n in masks]
    body_crop = crop
    crop = max(0, min(b[0] for b in every) - 6), max(0, min(b[1] for b in every) - 6), min(side, max(b[2] for b in every) + 6), min(side, max(b[3] for b in every) + 6)
    # The skin of the body gets the color of the face.
    if job["warm_hands"]:
        cheeks = Image.new("L", (side, side), 0)  # Neither a beard nor a red nose.
        high = mouth[1] - 14 * zoom if job.get("mask") else eye + 26 * zoom
        for d in (-1, 1):
            ImageDraw.Draw(cheeks).ellipse(tuple(int(v) for v in (mouth[0] + d * 52 * zoom - 20 * zoom, high, mouth[0] + d * 52 * zoom + 20 * zoom, high + 30 * zoom)), fill=255)

        def usually(picture, mask=None):
            """The color of the skin in the light, not of its shadows."""
            found = []
            for v in picture.split():
                counts = v.histogram(mask)
                rest, n = sum(counts) * 0.62, 0
                while rest > counts[n]:
                    rest, n = rest - counts[n], n + 1
                found.append(max(1, n))
            return found
        wanted = usually(parts["calm"].convert("RGB"), cheeks)
        spots, skin = Image.new("L", (side, side), 0), Image.new("L", (side, side), 0)
        pen, reach = ImageDraw.Draw(spots), 20 * unit
        for n in (0, 1):
            x = int(joints[n]["wrists"][0])
            pen.rectangle((0, 0, x - 8, side) if n == 0 else (x + 8, 0, side, side), fill=255)
        now = usually(body, ImageChops.darker(spots, solid))
        for n, d in enumerate((-1, 1)):
            x = joints[n]["shoulders"][0] + d * 25 * unit if job["arms"] else joints[n]["wrists"][0] - d * reach
            pen.rectangle((0, 0, x, side) if n == 0 else (x, 0, side, side), fill=255)
        if job["legs"]:
            pen.rectangle((0, joints[0]["knees"][1] - 20 * unit, side, joints[0]["ankles"][1] + 2 * unit), fill=255)
        # Where the drawing has bare skin, there is some; near the end of a sleeve or a skirt the color says it.
        hand = job.get("skin") or kinds[meant.getpixel((int(min(side - 1, joints[1]["wrists"][0] + 30 * unit)), int(joints[1]["wrists"][1])))]
        off = lambda a, b: sum(abs(v * 1000 // max(1, sum(a)) - w * 1000 // max(1, sum(b))) for v, w in zip(a, b))
        nearest = lambda a, b: off(a, b) < 70
        bare = Image.new("L", (side, side), 0)
        for k, color in enumerate(kinds):
            if sum(abs(a - b) for a, b in zip(color, hand)) < 90 and nearest(hand, color):
                bare.paste(255, (0, 0), meant.point([255 if v == k else 0 for v in range(256)]))
        bare = bare.filter(ImageFilter.MaxFilter(17)).filter(ImageFilter.MinFilter(35)).filter(ImageFilter.MaxFilter(19))
        maybe = ImageChops.subtract(bare.filter(ImageFilter.MaxFilter(27)), bare.filter(ImageFilter.MinFilter(27)))
        pale = skinned(body, None, 1.3, now)
        ImageDraw.Draw(pale).rectangle((0, 0, side, joints[0]["hips"][1]), fill=255)
        like = ImageChops.darker(pale, nearer(body, now, trunk)).filter(ImageFilter.MedianFilter(5))
        red, _, blue = body.split()
        if min(trunk) < 200:  # Very bright skin in the light has hardly any color.
            shiny = ImageChops.darker(blue.point([0] * 185 + [255] * 71), ImageChops.subtract(red, blue).point([0] * 9 + [255] * 247))
            like = ImageChops.lighter(like, shiny.filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(5)))
        skin = ImageChops.darker(spots, ImageChops.lighter(bare.filter(ImageFilter.MinFilter(27)), ImageChops.darker(maybe, like)))
        if chest.getextrema()[1] > 200:
            tone = ImageStat.Stat(body, chest.point([0] * 200 + [255] * 56)).median
            skin = ImageChops.lighter(skin, ImageChops.darker(chest, ImageChops.darker(skinned(body, None, 1.3, tone), nearer(body, tone, trunk))))
        # At the wrist all that is warm is skin, also in green or blue light, unless the sleeve is warm too.
        red, _, blue = body.split()
        warmth, zone = ImageChops.subtract(red, blue).point([0] * 20 + [255] * 236), Image.new("L", (side, side), 0)
        for n, d in enumerate((-1, 1)):
            x, y = (int(v) for v in joints[n]["wrists"])
            sleeve = ImageStat.Stat(body.crop((x - d * int(96 * unit) - 4, y - 6, x - d * int(96 * unit) + 4, y + 6))).median
            if sleeve[0] - sleeve[2] < 14:
                ends = sorted((x - d * 86 * unit, x + d * 14 * unit))
                ImageDraw.Draw(zone).rectangle((ends[0], 0, ends[1], side), fill=255)
        skin = ImageChops.lighter(skin, ImageChops.darker(zone, ImageChops.darker(warmth, nearer(body, now, job.get("top2") or (128, 128, 128)))))
        ImageDraw.Draw(skin).rectangle((0, 0, joints[0]["wrists"][0] - 14 * unit, side), fill=255)
        ImageDraw.Draw(skin).rectangle((joints[1]["wrists"][0] + 14 * unit, 0, side, side), fill=255)
        skin = skin.filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(7)).filter(ImageFilter.GaussianBlur(1.5))
        light, usual = body.convert("L"), max(1, now[0] * 0.299 + now[1] * 0.587 + now[2] * 0.114)
        # Its light and shadow stay, its color is that of the face: darker places a little redder, bright ones paler.
        warm = [[min(255, round(a * (v / usual) ** (p if v < usual else 0.45))) for v in range(256)] for a, p in zip(wanted, (0.82, 1.0, 1.05))]
        body.paste(Image.merge("RGB", [light.point(w) for w in warm]), (0, 0), skin)
    for name, mask in (("body", there), ("collar", front)):
        cut = body.copy()
        cut.putalpha(mask)
        cut.crop(body_crop).resize(made["size"], Image.LANCZOS).save(to / f"{name}.webp", quality=job["quality"], method=6)
    shrink = 384 / (crop[3] - crop[1])
    for name, face in parts.items():
        if job["warm"]:  # What is left of the background between strands of hair becomes a plain shadow. The eyes keep their color.
            red, middle, blue, there_ = face.split()
            most, keep, wide = red.point([min(255, v + 8) for v in range(256)]), Image.new("L", face.size, 0), abs(eyes[1][0] - eyes[0][0]) * 0.36
            for x, y in eyes:
                ImageDraw.Draw(keep).ellipse((x - wide, y - wide * 0.7, x + wide, y + wide * 0.7), fill=255)
            plain = Image.merge("RGB", (red, ImageChops.darker(middle, most), ImageChops.darker(blue, most)))
            face = Image.composite(face.convert("RGB"), plain, keep.filter(ImageFilter.GaussianBlur(6)))
            face.putalpha(there_)
        face = face.crop(crop)
        face = face.resize((round(face.width * shrink), 384), Image.LANCZOS)
        face.save(to / f"face-{name}.webp", quality=job["quality"], method=6)
    small = lambda p: [round((p[0] - crop[0]) * shrink, 1), round((p[1] - crop[1]) * shrink, 1)]
    face = {"neck": small(((stem[0] + stem[1]) / 2, under + 10 * unit / scale + 9 * zoom)), "chin": small((mouth[0], under)), "eyes": [small(e) for e in eyes], "mouth": small(mouth), "size": list(face.size)}
    (to / "puppet.json").write_text(json.dumps({"body": made, "face": face, "scale": round(scale * whole / shrink, 4)}), encoding="utf-8")
    return {"moved": moved}


if __name__ == "__main__":
    sys.path.insert(0, sys.argv[1])
    job = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    print(json.dumps({"open": opening, "close": closing, "find": finding, "cut": cutting, "puppet": puppet}[job["do"]](job)))
