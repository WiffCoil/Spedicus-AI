import hashlib
import http.server
import json
import threading
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlsplit

from spedicus.agent import savefile, shorts, tiktok
from tests.test_agent import Base
from tests.test_youtube import SignInTests as YouTubeSignIn

KEY, SECRET = "awx-key-123", "hush-hush-456"


class TikTok:
    """Answers the way TikTok's documentation says it does, and checks that it was asked that way too."""

    def __init__(self, test):
        site = self
        self.got, self.begun, self.tokens, self.trouble, self.states, self.revoked = b"", None, [], [], ["PROCESSING_UPLOAD", "SEND_TO_USER_INBOX"], []
        self.refuse = self.reason = self.lost = None
        self.scope, self.fresh = "video.upload", 0

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def answer(self, status, body=None):
                raw = json.dumps(body or {}).encode()
                self.send_response(status)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def fine(self, **data):
                self.answer(200, {"data": data, "error": {"code": "ok", "message": "", "log_id": "1"}})

            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                if self.path.startswith("/oauth/"):
                    test.assertEqual(self.headers["Content-Type"], "application/x-www-form-urlencoded")
                    form = {k: v[0] for k, v in parse_qs(body.decode()).items()}
                    if self.path == "/oauth/revoke/":
                        site.revoked.append(form)
                        return self.answer(200)
                    site.tokens.append(form)
                    if form.get("refresh_token") == "old":  # Refused inside an answer that looks fine.
                        return self.answer(200, {"error": "invalid_grant", "error_description": "Refresh token is invalid.", "log_id": "1"})
                    if form["client_secret"] != SECRET:
                        return self.answer(400, {"error": "odd_error", "error_description": f"Bad secret {form['client_secret']}", "log_id": "1"})
                    site.fresh += 1
                    return self.answer(200, {"access_token": "pass", "expires_in": 86400, "open_id": "o", "refresh_token": f"keep{site.fresh}", "scope": site.scope, "token_type": "Bearer"})
                test.assertEqual(self.headers["Content-Type"], "application/json; charset=UTF-8")
                if self.headers["Authorization"] != "Bearer pass":
                    return self.answer(401, {"error": {"code": "access_token_invalid", "message": "No.", "log_id": "1"}})
                if site.refuse:
                    return self.answer(site.refuse[0], {"error": {"code": site.refuse[1], "message": "Sorry.", "log_id": "1"}})
                if self.path == "/post/publish/inbox/video/init/":
                    site.begun = json.loads(body)["source_info"]
                    size, chunk, count = (site.begun[k] for k in ("video_size", "chunk_size", "total_chunk_count"))
                    test.assertEqual(count, size // chunk)
                    return self.fine(publish_id="v_inbox~1", upload_url=site.address + "/upload?id=1")
                test.assertEqual((self.path, json.loads(body)), ("/post/publish/status/fetch/", {"publish_id": "v_inbox~1"}))
                state = site.states.pop(0) if len(site.states) > 1 else site.states[0]
                self.fine(status=state, **({"fail_reason": site.reason} if state == "FAILED" else {}))

            def do_PUT(self):
                piece = self.rfile.read(int(self.headers["Content-Length"]))
                if site.trouble:
                    return self.answer(site.trouble.pop(0))
                span, size = self.headers["Content-Range"].removeprefix("bytes ").split("/")
                first, last = map(int, span.split("-"))
                test.assertEqual((first, last - first + 1, int(size)), (len(site.got), len(piece), site.begun["video_size"]))
                test.assertIsNone(self.headers["Authorization"])
                site.got += piece
                whole = len(site.got) == int(size)
                if whole and site.lost:  # Everything arrived, but the answer does not come back.
                    site.trouble = [site.lost] * 9
                    return self.answer(site.lost)
                self.answer(201 if whole else 206)

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.address = f"http://127.0.0.1:{server.server_address[1]}"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        test.addCleanup(server.server_close)
        test.addCleanup(server.shutdown)
        for name, value in (("API", self.address), ("PIECE", 10_000)):
            patch = mock.patch.object(tiktok, name, value)
            patch.start()
            test.addCleanup(patch.stop)
        patch = mock.patch.object(tiktok.time, "sleep")
        patch.start()
        test.addCleanup(patch.stop)


def film(folder, size=25_600, facts=shorts.CONFIRMED):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "video.mp4").write_bytes((bytes(range(256)) * (size // 256 + 1))[:size])
    (folder / "post.txt").write_text("Three hearts\n\nOdd but true.\n\n#ocean\n", encoding="utf-8")
    (folder / "facts.txt").write_text(facts, encoding="utf-8")
    return folder / "video.mp4"


class InboxTests(Base):
    def setUp(self):
        super().setUp()
        self.site = TikTok(self)
        self.video = film(self.box.folder / "Shorts" / "Hearts")
        self.record = self.video.with_name("video posted.txt")

    def connect(self, refresh="keep0", secret=SECRET):
        self.box.tiktok._save({"key": KEY, "secret": secret, "refresh": refresh})

    def send(self, works=True, **args):
        return (self.ok if works else self.bad)("send_to_tiktok", video="Shorts/Hearts", **args)

    def test_it_goes_to_the_inbox_and_is_not_called_posted(self):
        self.assertIn("open Settings", self.send(False))
        self.connect()
        told = self.send()
        self.assertEqual(self.site.got, self.video.read_bytes())
        self.assertEqual(self.site.begun, {"source": "FILE_UPLOAD", "video_size": 25_600, "chunk_size": 10_000, "total_chunk_count": 2})
        for part in ("inbox", "NOT posted", "Three hearts", "#ocean", "AI-generated"):
            self.assertIn(part, told)
        self.assertEqual(self.record.read_text().split(",")[0], "TikTok")
        self.assertIn("not posted", self.record.read_text())
        self.assertEqual(json.loads(self.box.tiktok.path.read_text())["refresh"], "keep1")  # The new key replaces the old one.
        log = (self.box.home / "actions.jsonl").read_text()
        for code in (SECRET, "keep0", "keep1", "Bearer"):
            self.assertNotIn(code, told + log)

    def test_the_size_of_the_pieces(self):
        self.connect()
        for size, chunk, count in ((300, 300, 1), (10_000, 10_000, 1), (19_999, 19_999, 1), (20_000, 10_000, 2), (39_999, 10_000, 3)):
            film(self.video.parent, size)
            self.site.got = b""
            self.assertIs(self.box.tiktok.post(self.video, self.box.stopping), True)
            self.assertEqual((self.site.begun["chunk_size"], self.site.begun["total_chunk_count"], len(self.site.got)), (chunk, count, size))

    def test_the_real_pieces_keep_to_the_rules(self):
        mock.patch.stopall()
        self.assertTrue(5_000_000 <= tiktok.PIECE <= 64_000_000 and 2 * tiktok.PIECE <= 64_000_000)

    def test_never_twice_unless_the_user_says_so(self):
        self.connect()
        self.record.write_text("YouTube, public, 2026-12-01 10:00: https://youtu.be/x\n")
        self.send()  # That it is on YouTube does not matter here.
        self.assertIn("Already sent", self.send(False))
        self.assertIn("Already sent", self.send(False, again=True))  # The model cannot decide that.
        self.box.asked, self.site.got = "Send it again", b""
        self.send(again=True)
        self.assertIn("Already posted", self.bad("post_video", video="Shorts/Hearts", visibility="public"))

    def test_sent_but_not_written_down_does_not_go_again(self):
        self.connect()
        with mock.patch("spedicus.agent.tools.open", create=True, side_effect=OSError("full")):
            self.assertIn("NOT posted", self.box.send_to_tiktok("Shorts/Hearts"))
        self.assertFalse(self.record.exists())
        self.assertIn("Already sent", self.send(False))

    def test_unconfirmed_facts_are_not_sent(self):
        self.connect()
        film(self.video.parent, facts=f"{shorts.UNCONFIRMED}\n\nNOT CONFIRMED: It has nine lives.\n")
        self.assertIn("nine lives", self.send(False, unconfirmed=True))
        self.assertEqual(self.site.tokens, [])
        self.box.turn += 1
        self.send(unconfirmed=True)

    def test_it_goes_on_after_trouble(self):
        self.connect()
        self.site.trouble = [503, 500]
        self.send()
        self.assertEqual(self.site.got, self.video.read_bytes())
        self.record.unlink()
        self.site.got, self.site.trouble = b"", [403]
        self.assertIn("error 403", self.send(False))
        self.assertFalse(self.record.exists())

    def test_a_lost_answer_does_not_send_it_twice(self):
        self.connect()
        self.site.lost = 503
        self.assertIn("NOT posted", self.send())
        self.assertTrue(self.record.exists())
        self.record.unlink()
        self.site.got, self.site.trouble, self.site.states = b"", [], ["PROCESSING_UPLOAD"]
        self.assertIn("Look in your TikTok inbox before", self.send(False))

    def test_slow_and_failed_processing(self):
        self.connect()
        self.site.states = ["PROCESSING_UPLOAD"]
        told = self.send()
        self.assertIn("still working on it", told)
        self.assertNotIn("is in the user's TikTok inbox", told)
        self.record.unlink()
        self.site.got, self.site.states, self.site.reason = b"", ["FAILED"], "duration_check_failed"
        self.assertIn("too short or too long", self.send(False))
        self.assertFalse(self.record.exists())

    def test_problems_are_said_plainly_and_without_codes(self):
        self.connect("old")
        self.assertIn("Connect TikTok again", self.send(False))
        self.connect(secret="other-secret-9")
        told = self.send(False)
        self.assertIn("error 400", told)
        self.assertNotIn("other-secret-9", told)
        self.connect()
        for refuse, part in (((403, "spam_risk_too_many_pending_share"), "takes no more"), ((429, "rate_limit_exceeded"), "pause"), ((200, "scope_not_authorized"), "permission")):
            self.site.refuse = refuse
            self.assertIn(part, self.send(False))

    def test_a_refusal_in_a_fine_looking_answer_hides_codes(self):
        self.connect()
        with mock.patch.object(self.box.tiktok, "_send", return_value=(200, {}, json.dumps({"error": "odd", "error_description": f"{SECRET} keep0 no"}).encode())):
            told = self.send(False)
        self.assertNotIn(SECRET, told)
        self.assertNotIn("keep0", told)

    def test_stopping(self):
        self.connect()
        self.box.stopping.set()
        self.assertIn("Stopped by the user", self.send(False))
        self.assertEqual(self.site.got, b"")

    def test_the_sign_in_is_not_in_a_save_file(self):
        self.connect()
        (self.box.home / "schedule.json").write_text("{}")
        (self.box.home / "memory.json").write_text("[]")
        self.assertEqual(list(savefile._ours(self.box.home)), ["memory.json"])


class SignInTests(YouTubeSignIn):
    test_signing_in_and_out = test_upload = None

    def test_tiktok(self):
        site = TikTok(self)
        own = {"key": KEY, "secret": SECRET}
        for body in (own, {}):
            self.assertEqual(self.send("/api/tiktok", body, owner=False)[0], 403)
        for bad in ({"key": KEY}, {"key": KEY, "secret": " "}, {"key": "a b c d e f g", "secret": SECRET}):
            status, told = self.send("/api/tiktok", bad)
            self.assertEqual(status, 400)
            self.assertNotIn(SECRET, told)
        address = json.loads(self.send("/api/tiktok", own)[1])["address"]
        asked = {k: v[0] for k, v in parse_qs(urlsplit(address).query).items()}
        self.assertTrue(address.startswith("https://www.tiktok.com/v2/auth/authorize/?"))
        self.assertEqual((asked["scope"], asked["client_key"], asked["response_type"], asked["code_challenge_method"]), ("video.upload", KEY, "code", "S256"))
        self.assertEqual(asked["redirect_uri"], f"http://127.0.0.1:{self.server.server_address[1]}/tiktok/")
        self.assertNotIn(SECRET, address)
        back = "/tiktok/?state="
        self.assertIn("not finished", self.send(back + "guess&code=x")[1])
        self.assertIn("not finished", self.send(f"{back}{asked['state']}&error=access_denied")[1])
        self.assertEqual(site.tokens, [])
        self.assertFalse(json.loads(self.send("/api/state")[1])["tiktok"])
        self.assertIn("TikTok is connected", self.send(f"{back}{asked['state']}&code=yes%2A1&scopes=video.upload")[1])
        self.assertEqual((site.tokens[0]["code"], site.tokens[0]["redirect_uri"], site.tokens[0]["grant_type"]), ("yes*1", asked["redirect_uri"], "authorization_code"))
        verifier = site.tokens[0]["code_verifier"]
        self.assertTrue(43 <= len(verifier) <= 128)
        self.assertEqual(hashlib.sha256(verifier.encode()).hexdigest(), asked["code_challenge"])  # In hex, unlike everybody else.
        state = self.send("/api/state")[1]
        self.assertTrue(json.loads(state)["tiktok"])
        for code in (SECRET, "keep1", KEY):
            self.assertNotIn(code, state)
        self.assertIn("not finished", self.send(f"{back}{asked['state']}&code=yes")[1])  # Works once.
        self.assertEqual(self.send("/api/tiktok", {})[0], 200)
        self.assertFalse(self.box.tiktok.path.exists())
        self.assertEqual(site.revoked, [{"client_key": KEY, "client_secret": SECRET, "token": "pass"}])

    def test_without_the_permission_it_is_not_connected(self):
        site = TikTok(self)
        site.scope = "user.info.basic"
        asked = parse_qs(urlsplit(self.box.tiktok.begin(KEY, SECRET, "http://127.0.0.1:1/tiktok/")).query)
        self.assertIn("did not give permission", self.send(f"/tiktok/?state={asked['state'][0]}&code=x")[1])
        self.assertFalse(self.box.tiktok.connected)


del Base, YouTubeSignIn
if __name__ == "__main__":
    unittest.main()
