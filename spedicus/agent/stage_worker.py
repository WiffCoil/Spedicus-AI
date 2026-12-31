"""Draw a cartoon: python stage_worker.py ADDON_FOLDER JOB_FILE FFMPEG OUT_FOLDER

The drawing is done by stage/play.js in a small browser without a window, which gets one page from
this program and nothing from the internet. The job is JSON: {"book": {name: shapes}, "shots": [...],
"timeline": [{"start", "end", "words"}], "rate"} and either "stills": [frame numbers], which makes
still-NUMBER.jpg, or "parts": how many browsers draw at once, which makes part0.mp4 and so on. With
{"sheets": [shapes]} it draws those things alone: sheet-NUMBER.jpg. Beside each still of the drawn stage, still-NUMBER.json says where
the heads are and what the place looks like without the actors. With {"critic": {"styled": [pictures], "plain": [pictures]}} nothing
is drawn: critic.json has what stage/critic.js measured in those pictures, see critic.py.
"""
import json
import os
import secrets
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

STAGE = Path(__file__).with_name("stage")
FILES = {"index.html": "text/html", **dict.fromkeys(("people.js", "form.js", "stage.js", "hair.js", "face.js", "body.js", "puppet.js", "rooms.js", "animals.js", "play.js", "three.js", "paints.js", "studio.js", "brush.js", "critic.js", "looks.js", "solid.js", "things.js", "world.js", "build.js", "act.js",
                                                      "scheme.js", "tale.js", *(f.name for f in STAGE.glob("scheme_*.js"))), "text/javascript")}
# How the browser reaches the graphics card for solid films. Where that fails, it draws them without one, which takes longer.
CARD = {"win32": ["--enable-gpu", "--use-angle=d3d11"], "darwin": ["--enable-gpu", "--use-angle=metal"]}.get(sys.platform)
TRIES = 4  # How often the drawing goes on where it stopped, before the film is given up.
QUIET = 180  # Seconds without a new picture after which something is wrong. The first one takes longest.
NO_CARD = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]

browsers = []  # Those that draw right now.


def outlive(parent):
    """Wait until the program that asked for the film is gone. Returns False if that cannot be known."""
    if sys.platform != "win32":
        while os.getppid() == parent:
            time.sleep(1)
        return True
    import ctypes
    system = ctypes.WinDLL("kernel32")
    system.OpenProcess.restype, system.OpenProcess.argtypes = ctypes.c_void_p, (ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32)
    system.WaitForSingleObject.restype, system.WaitForSingleObject.argtypes = ctypes.c_uint32, (ctypes.c_void_p, ctypes.c_uint32)
    handle = system.OpenProcess(0x100000, False, parent)  # The right to wait for it, and no other.
    return bool(handle) and system.WaitForSingleObject(handle, 0xFFFFFFFF) == 0


def follow(parent):
    """Whoever closes the window of Spedicus while he films ends him at once, and he can end nothing any more. Four browsers would go on drawing for half an hour."""
    if outlive(parent):
        for browser in list(browsers):
            browser.kill()
        os._exit(1)


def main(addon, job, ffmpeg, out):
    job, out = json.loads(Path(job).read_text(encoding="utf-8")), Path(out)
    if "parts" in job:
        total = round(job["timeline"][-1]["end"] * job["rate"])
        cuts = [total * n // job["parts"] for n in range(job["parts"] + 1)]
        job["frames"] = [list(range(a, b)) for a, b in zip(cuts, cuts[1:])]
    elif "stills" in job:
        job["frames"] = [job["stills"]]
    parts, wanted = len(job.get("frames", [0])), job.get("frames")
    secret, films, trouble, broken, came, finished = secrets.token_hex(12), {}, [], [], [], threading.Semaphore(0)
    kept, turns = [set() for _ in range(parts)], [threading.Lock() for _ in range(parts)]  # Which pictures are there. One may come twice.
    if "parts" in job:
        for n in range(parts):
            films[n] = subprocess.Popen(
                [ffmpeg, "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(job["rate"]), "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264",
                 "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", "-video_track_timescale", "15360", str(out / f"part{n}.mp4")],
                stdin=subprocess.PIPE)

    once, ended = threading.Lock(), set()

    class Answer(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"  # One connection for all pictures. With a new one for each, Windows sometimes drops one.
        disable_nagle_algorithm = True

        def log_message(self, *args):
            pass

        def reply(self, body=b"", kind="text/plain", code=200):
            self.send_response(code)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            name = self.path.removeprefix(f"/{secret}/")
            if name == "job":
                left = {"frames": [[n for n in part if n not in have] for part, have in zip(wanted, kept)]} if wanted else {}
                self.reply(json.dumps({**job, **left, "unpainted": not ways[0]}).encode(), "application/json")
            elif name.endswith(".ttf") and (STAGE / "fonts" / Path(name).name).is_file():  # The lettering of an art style.
                self.reply((STAGE / "fonts" / Path(name).name).read_bytes(), "font/ttf")
            elif name.startswith("critic/") and "critic" in job:  # Only the pictures that the job names.
                _, kind, number = name.split("/")
                self.reply(Path(job["critic"][kind][int(number)]).read_bytes(), "image/jpeg")
            elif name in FILES:
                self.reply((STAGE / name).read_bytes(), FILES[name])
            else:
                self.reply(code=404)

        def do_POST(self):
            size = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(size)
            if len(body) < size:  # It broke off on the way, and is sent again.
                self.close_connection = True
                return
            where = urlsplit(self.path)
            name, asked = where.path.removeprefix(f"/{secret}/"), parse_qs(where.query)
            if name == "frame":
                part, number = int(asked["part"][0]), int(asked["n"][0])
                with turns[part]:
                    if number not in kept[part]:
                        try:
                            if films:
                                films[part].stdin.write(body)
                            else:
                                (out / f"{'sheet' if 'sheets' in job else 'still'}-{number}.jpg").write_bytes(body)
                        except (OSError, ValueError) as exc:
                            broken.append(f"The film could not be written to the disk: {exc}")
                            return self.reply(broken[0].encode(), code=500)
                        kept[part].add(number)
                        came.append(number)
            elif name in ("note", "critic"):
                (out / ("critic.json" if name == "critic" else f"still-{int(asked['n'][0])}.json")).write_bytes(body)
            elif name in ("done", "failed"):
                with once:
                    if name == "failed":
                        trouble.append(body.decode("utf-8", "replace"))
                    if name == "failed" or where.query not in ended:
                        ended.add(where.query)
                        finished.release()
            else:
                return self.reply(code=404)
            self.reply()

    class Server(ThreadingHTTPServer):
        request_queue_size = 64

        def handle_error(self, request, client_address):
            pass  # A connection that was lost. The picture comes again.

    server = Server(("127.0.0.1", 0), Answer)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    program = next(p for p in Path(addon).glob("chrome-headless-shell*/chrome-headless-shell*") if p.suffix in ("", ".exe"))
    # An art style over the drawn stage is painted by the graphics card as well. If neither way works, the film is drawn in its usual look rather than not at all.
    styled = any(shot.get("look") for shot in job.get("shots", ()))
    ways = [way for way in (CARD, NO_CARD) if way] if job.get("solid") or styled else [[]]
    if styled and not job.get("solid"):  # Everything but the style is drawn by the processor as always, which is four times as quick as a graphics card that is only imitated.
        ways = [*([*way, "--disable-accelerated-2d-canvas"] for way in ways), []]
    for turn in range(1, TRIES + len(ways)):
        way, had = ways[0], len(came)
        trouble.clear()
        ended.clear()
        draw(program, way, parts, f"http://127.0.0.1:{server.server_port}/{secret}/index.html", trouble, finished, came)
        if not trouble:
            break
        if broken or turn == TRIES + len(ways) - 1 or len(came) == had and len(ways) == 1:
            sys.exit(broken[0] if broken else f"The cartoon could not be drawn. It was started {turn} times, and {len(came)} pictures were there. The last time: {trouble[0][:400]}")
        if len(ways) > 1 and (len(came) == had or turn == TRIES - 1):  # The graphics card does not do it, so the processor draws the rest.
            ways.pop(0)
    for film in films.values():
        film.stdin.close()
        if film.wait():
            sys.exit("The cartoon could not be saved.")


def draw(program, way, parts, page, trouble, finished, came=()):
    """Open the page in as many browsers as there are parts, and wait until all of them are done or one has trouble."""
    browsers.clear()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        try:
            for n in range(parts):
                browsers.append(subprocess.Popen(
                    [str(program), "--no-first-run", "--hide-scrollbars", "--remote-debugging-port=0", "--no-proxy-server", *way, *(["--ignore-gpu-blocklist"] if way else []),
                     f"--user-data-dir={temp}/{n}", *(["--no-sandbox"] if sys.platform == "linux" else []), f"{page}#{n}/{parts}"],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            seen, since = len(came), time.monotonic()
            for _ in range(parts):
                while not finished.acquire(timeout=2):
                    if len(came) > seen:
                        seen, since = len(came), time.monotonic()
                    if any(b.poll() is not None for b in browsers):
                        trouble.append("the drawing browser stopped by itself")
                        break
                    if time.monotonic() - since > QUIET:
                        trouble.append("the drawing browser did not draw anything for three minutes")
                        break
                if trouble:
                    break
        finally:
            for browser in browsers:
                browser.kill()
                browser.wait()
    while finished.acquire(blocking=False):  # What the others still said belongs to this try.
        pass


if __name__ == "__main__":
    threading.Thread(target=follow, args=(os.getppid(),), daemon=True).start()
    main(*sys.argv[1:])
