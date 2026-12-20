"""Per-user Anki collections kept in the function's /tmp, synced with AnkiWeb.

Design rules:
- Uses Anki's own sync code (the `anki` package); no reimplemented protocol.
- The server copy is disposable: it is a downloaded mirror of AnkiWeb.
- Never performs a full upload. If AnkiWeb asks for one, we stop and say so.
- Every rating is pushed to AnkiWeb before rate_card returns.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import threading
import time
from dataclasses import dataclass, field

from anki.collection import Collection
from anki.sync_pb2 import SyncAuth
from anki.sync_pb2 import SyncCollectionResponse as R
from cryptography.fernet import Fernet, InvalidToken

ROOT = os.environ.get("ANKI_VOICE_DATA", os.path.join(tempfile.gettempdir(), "anki-voice"))
PULL_INTERVAL_S = 15  # skip a pull-sync if we synced this recently


class UserError(Exception):
    """An error whose message is safe and useful to show the user."""


# --- credentials token -------------------------------------------------------

def _fernet() -> Fernet:
    key = os.environ.get("ANKI_VOICE_SECRET")
    if not key:
        raise RuntimeError("ANKI_VOICE_SECRET is not set on the server")
    return Fernet(key.encode())


@dataclass(frozen=True)
class Creds:
    username: str
    hkey: str
    endpoint: str | None

    @property
    def uid(self) -> str:
        return hashlib.sha256(self.hkey.encode()).hexdigest()[:20]

    def to_token(self) -> str:
        raw = json.dumps({"v": 1, "u": self.username, "k": self.hkey, "e": self.endpoint})
        return _fernet().encrypt(raw.encode()).decode()

    @staticmethod
    def from_token(token: str) -> "Creds":
        try:
            d = json.loads(_fernet().decrypt(token.encode()))
        except (InvalidToken, ValueError) as e:
            raise UserError("This connector link is invalid. Make a new one on the setup page.") from e
        return Creds(d["u"], d["k"], d.get("e"))


def login(username: str, password: str, endpoint: str | None) -> Creds:
    """Exchange an AnkiWeb (or self-hosted) login for a host key. Password is not kept."""
    d = tempfile.mkdtemp(prefix="login-", dir=_ensure_root())
    try:
        col = Collection(os.path.join(d, "collection.anki2"))
        try:
            auth = col.sync_login(username, password, endpoint or None)
        finally:
            col.close()
    except Exception as e:  # anki raises SyncError with a readable message
        raise UserError(f"Login failed: {e}") from e
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return Creds(username, auth.hkey, endpoint or None)


def _ensure_root() -> str:
    os.makedirs(ROOT, exist_ok=True)
    return ROOT


# --- per-user collection -----------------------------------------------------

@dataclass
class UserCollection:
    creds: Creds
    lock: threading.Lock = field(default_factory=threading.Lock)
    col: Collection | None = None
    endpoint: str | None = None
    last_sync: float = 0.0

    @property
    def path(self) -> str:
        return os.path.join(_ensure_root(), self.creds.uid, "collection.anki2")

    def auth(self) -> SyncAuth:
        ep = self.endpoint or self.creds.endpoint
        return SyncAuth(hkey=self.creds.hkey, endpoint=ep) if ep else SyncAuth(hkey=self.creds.hkey)

    def open(self) -> Collection:
        if self.col is None:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            self.col = Collection(self.path)
            self.last_sync = 0.0
        return self.col

    def sync(self, force: bool = False) -> str:
        """Two-way incremental sync. Returns what happened."""
        col = self.open()
        if not force and time.time() - self.last_sync < PULL_INTERVAL_S:
            return "skipped"
        try:
            out = col.sync_collection(self.auth(), False)
        except Exception as e:
            raise UserError(_sync_message(e)) from e
        if out.new_endpoint:
            self.endpoint = out.new_endpoint
        if out.required in (R.FULL_DOWNLOAD, R.FULL_SYNC):
            # Our copy is a disposable mirror: replace it with AnkiWeb's.
            col.close_for_full_sync()
            try:
                col.full_upload_or_download(
                    auth=self.auth(), server_usn=out.server_media_usn, upload=False
                )
            except Exception as e:
                self.col = None
                raise UserError(_sync_message(e)) from e
            col.reopen(after_full_sync=True)
            result = "downloaded"
        elif out.required == R.FULL_UPLOAD:
            raise UserError(
                "AnkiWeb has no collection to download. Sync from your phone or computer first."
            )
        else:
            result = "synced"
        self.last_sync = time.time()
        return result


def _sync_message(e: Exception) -> str:
    msg = str(e) or e.__class__.__name__
    if "auth" in msg.lower() or "password" in msg.lower():
        return "AnkiWeb rejected the saved login. Make a new connector link on the setup page."
    return f"Sync with AnkiWeb failed: {msg}"


_users: dict[str, UserCollection] = {}
_users_lock = threading.Lock()


def get_user(creds: Creds) -> UserCollection:
    with _users_lock:
        u = _users.get(creds.uid)
        if u is None:
            u = _users[creds.uid] = UserCollection(creds)
        return u
