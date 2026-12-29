"""Send finished videos to the inbox of the user's own TikTok account, through TikTok's official way in.

The user makes a free developer app once and signs in on TikTok's page. Spedicus never sees the password.
It asks only for the right to put a video in the inbox (video.upload). TikTok lets nobody but the user post it
from there, so nothing here may ever say that a video was posted.
"""
import hashlib
import json
import re
import secrets
import threading
import time
from urllib.parse import urlencode

from .transfers import Transfer
from .youtube import Account, PostError

SIGN_IN = "https://www.tiktok.com/v2/auth/authorize/"
API = "https://open.tiktokapis.com/v2"
SCOPE = "video.upload"
PIECE = 10_000_000  # Bytes sent at a time. TikTok wants 5 to 64 MB, and what is left over goes with the last piece.
LOOKS, PAUSE = 60, 5  # How often it asks whether the video has arrived, and the seconds between. TikTok allows 30 a minute.
FORM = {"Content-Type": "application/x-www-form-urlencoded"}
WHY = {"invalid_grant": "The sign-in has ended. Connect TikTok again in Settings.",
       "access_token_invalid": "The sign-in has ended. Connect TikTok again in Settings.",
       "invalid_client": "TikTok does not know this client key and secret. Copy them again from your app and connect again.",
       "scope_not_authorized": "TikTok did not give permission to upload. Connect it again in Settings and allow the upload of videos.",
       "auth_removed": "You took the permission back while the video was on its way. Connect TikTok again in Settings.",
       "spam_risk_too_many_pending_share": "Five videos of the last 24 hours still wait in your TikTok inbox, and TikTok takes no more. Post them or throw them away in the app first.",
       "spam_risk_user_banned_from_posting": "TikTok does not let this account post at the moment.",
       "rate_limit_exceeded": "TikTok wants a pause. Try again in some minutes.",
       "file_format_check_failed": "TikTok does not take this kind of video file.",
       "duration_check_failed": "The video is too short or too long for TikTok.",
       "frame_rate_check_failed": "TikTok does not take the number of pictures a second in this video.",
       "picture_size_check_failed": "TikTok does not take the size of the picture in this video."}


def refused(why, status, detail=""):
    text = WHY.get(why) or f"TikTok refused with error {status}. {re.sub('<[^>]+>', '', detail)[:300]}".strip()
    problem = PostError(text)
    problem.again = isinstance(status, int) and status >= 500
    return problem


class TikTok(Account):
    file, company = "tiktok.json", "TikTok"

    def __init__(self, home):
        super().__init__(home)
        self.lock = threading.Lock()  # TikTok may give a new key each time it is asked, and then only the newest works.

    def begin(self, key, secret, back):
        """Take the two codes of the user's app and return the address of TikTok's sign-in page."""
        key, secret = str(key).strip(), str(secret).strip()
        if not all(re.fullmatch(r"[\w-]{6,200}", code) for code in (key, secret)):
            raise PostError("Copy the client key and the client secret from your app on developers.tiktok.com, each into its own box.")
        with self.lock:
            self._save({"key": key, "secret": secret})
        verifier, state = secrets.token_urlsafe(64), secrets.token_urlsafe(24)
        self.waiting = {state: (verifier, back)}
        # Everybody else wants this in base64. TikTok wants it in hex.
        challenge = hashlib.sha256(verifier.encode()).hexdigest()
        return SIGN_IN + "?" + urlencode({
            "client_key": key, "redirect_uri": back, "response_type": "code", "scope": SCOPE,
            "state": state, "code_challenge": challenge, "code_challenge_method": "S256"})

    def finish(self, state, code):
        """The user came back from TikTok's page."""
        if state not in self.waiting or not code:
            raise PostError("The sign-in was not finished. Try again from Settings.")
        verifier, back = self.waiting.pop(state)
        with self.lock:
            saved = self._load()
            if not saved.get("key"):
                raise PostError("The sign-in was not finished. Try again from Settings.")
            reply = self._token(saved, grant_type="authorization_code", code=code, code_verifier=verifier, redirect_uri=back)
            if SCOPE not in re.split(r"[,\s]+", reply.get("scope") or SCOPE) or not reply.get("refresh_token"):
                raise PostError(WHY["scope_not_authorized"])
            self._save({**saved, "refresh": reply["refresh_token"]})

    def disconnect(self):
        with self.lock:
            saved = self._load()
            self.path.unlink(missing_ok=True)
        self.waiting = {}
        if saved.get("refresh"):
            try:  # TikTok takes back the permission only for a key that is fresh.
                access = self._token(saved, grant_type="refresh_token", refresh_token=saved["refresh"])["access_token"]
                self._send("POST", API + "/oauth/revoke/", urlencode({"client_key": saved["key"], "client_secret": saved["secret"], "token": access}).encode(), FORM)
            except PostError:
                pass  # Forgotten here in any case.

    def _token(self, saved, **more):
        body = urlencode({"client_key": saved["key"], "client_secret": saved["secret"], **more}).encode()
        reply = self._read(self._send("POST", API + "/oauth/token/", body, FORM)[2])
        if not reply.get("access_token"):  # A refusal can come in an answer that looks fine from outside.
            raise refused(str(reply.get("error") or ""), "in the sign-in", self._without(saved, more, reply.get("error_description")))
        return reply

    @staticmethod
    def _without(saved, more, text):
        """What TikTok says about an error, without the codes that were sent, should it repeat them."""
        for code in (*saved.values(), *more.values()):
            text = str(text or "").replace(code, "…")
        return text

    def _access(self):
        with self.lock:
            saved = self._load()
            if not saved.get("refresh"):
                raise PostError("TikTok is not connected yet. Tell the user to open Settings and connect it.")
            reply = self._token(saved, grant_type="refresh_token", refresh_token=saved["refresh"])
            if reply.get("refresh_token", saved["refresh"]) != saved["refresh"]:
                self._save({**saved, "refresh": reply["refresh_token"]})
            return reply["access_token"]

    @staticmethod
    def _read(raw):
        try:
            reply = json.loads(raw)
            if isinstance(reply, dict):
                return reply
        except ValueError:
            pass
        raise PostError("TikTok gave an answer that makes no sense. Try again later.")

    @staticmethod
    def _explain(status, raw):
        try:
            error = json.loads(raw)["error"]
            why, detail = (error, "") if isinstance(error, str) else (str(error.get("code") or ""), str(error.get("message") or ""))
        except (ValueError, KeyError, TypeError, AttributeError):
            why = detail = ""
        return refused(why, status, detail or why)

    def _call(self, path, access, what):
        reply = self._read(self._send("POST", API + path, json.dumps(what).encode(), {
            "Authorization": f"Bearer {access}", "Content-Type": "application/json; charset=UTF-8"})[2])
        error = reply.get("error") or {}
        error = error if isinstance(error, dict) else {"code": str(error)}
        if error.get("code", "ok") != "ok":
            raise refused(error["code"], error["code"], str(error.get("message") or ""))
        return reply.get("data") or {}

    def post(self, video, stopping):
        """Put a video in the user's TikTok inbox. Returns whether TikTok has said that it is there."""
        access, size = self._access(), video.stat().st_size
        count = max(1, size // PIECE)
        begun = self._call("/post/publish/inbox/video/init/", access, {"source_info": {
            "source": "FILE_UPLOAD", "video_size": size, "chunk_size": PIECE if count > 1 else size, "total_chunk_count": count}})
        if not begun.get("upload_url") or not begun.get("publish_id"):
            raise PostError("TikTok gave an answer that makes no sense. Try again later.")
        with Transfer("TikTok: " + video.parent.name, video.name, size, "up") as shown, open(video, "rb") as file:
            for number in range(count):
                first = number * PIECE
                last = size if number == count - 1 else first + PIECE
                file.seek(first)
                piece = file.read(last - first)
                try:
                    self._piece(begun["upload_url"], piece, f"bytes {first}-{last - 1}/{size}", stopping)
                except PostError as exc:
                    if last < size or stopping.is_set():
                        raise
                    # Perhaps only the answer to the last piece got lost. Then the video is there, and must not go a second time.
                    if not self._arrived(access, begun["publish_id"], stopping, 3):
                        raise PostError(f"{exc} Look in your TikTok inbox before you try again: the video may have arrived all the same.") from None
                shown.at(last)
        return bool(self._arrived(access, begun["publish_id"], stopping, LOOKS))

    def _piece(self, address, piece, span, stopping):
        for failed in range(1, 7):
            if stopping.is_set():
                raise PostError("Stopped by the user. Nothing was sent to the inbox.")
            try:
                return self._send("PUT", address, piece, {"Content-Type": "video/mp4", "Content-Range": span})
            except PostError as exc:
                if not getattr(exc, "again", False) or failed > 5:
                    raise
                time.sleep(min(30, 2 ** failed))

    def _arrived(self, access, which, stopping, looks):
        """True once it is in the inbox, False if TikTok is still busy with it, None if nobody can say."""
        known = None
        for look in range(looks):
            if look:
                time.sleep(PAUSE)
            try:
                found = self._call("/post/publish/status/fetch/", access, {"publish_id": which})
            except PostError:  # The video is with TikTok already. That it cannot be asked now changes nothing about that.
                continue
            if found.get("status") == "FAILED":
                raise refused(found.get("fail_reason") or "", found.get("fail_reason") or "unknown", "The video did not arrive in your inbox.")
            if found.get("status") in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE"):
                return True
            known = False
            if stopping.is_set():
                break
        return known
