# Linglong: voice Anki review in ChatGPT

Review your Anki cards out loud with ChatGPT or Claude on your phone. Ratings sync to AnkiWeb, so AnkiMobile, AnkiDroid and desktop Anki stay current. No computer needs to be on, and there's no database.

```
ChatGPT voice ──MCP──▶ this server (Vercel) ──Anki's own sync code──▶ AnkiWeb ◀── your phone / computer
```

## Use it

Open the deployed site, enter your AnkiWeb login, and copy the link it gives you. In ChatGPT on the web, open Settings → Apps → Advanced settings, turn on Developer mode, and create an app with that link and **No authentication**. On your phone, turn on the app in a chat, tap voice, and say "quiz me on Spanish".

The review rules (persona, grading scale, confirm-before-rating) reach ChatGPT automatically as MCP server `instructions`, so there's no prompt to paste. If ChatGPT ignores them, the setup page has a copy to paste into a Project.

> **Unofficial.** AnkiWeb's [terms](https://ankiweb.net/account/terms) don't allow third-party clients, and AnkiWeb can suspend sync for an account. Your cards stay on your devices either way. To stay within the terms, run the official sync server (`python -m anki.syncserver`), point your Anki apps at it, and enter its URL under "Self-hosted sync server" on the setup page.

## How it works

- **No database.** Your password is used once to get an AnkiWeb host key. The host key is encrypted with the server secret (Fernet) and embedded in your connector link. Anyone with the link can review and rate your cards, so treat it like a password.
- **Sync** uses the official `anki` Python package, so the server is a real Anki client and not a reimplementation. Each serverless instance keeps a disposable mirror of your collection in `/tmp`, downloaded from AnkiWeb on cold start and synced in both directions as you review.
- **Never overwrites AnkiWeb.** The server only ever does full *downloads*. If AnkiWeb asks for a full upload, it stops and says so.
- **Every rating is saved before `rate_card` returns.** The server syncs first, so a review done on the phone meanwhile is detected. It then answers the card and pushes, and checks that the review reached AnkiWeb (`saved_to_ankiweb`).
- **No double ratings.** `review_token` encodes the card's review count. A retry, or a card already reviewed on another device, returns `already_rated` and changes nothing.
- **Tools:** `list_decks`, `get_due_cards` (question only), `present_card` (answer + next intervals), `rate_card`. Nothing can edit, delete, bury or suspend cards. Selecting a deck changes Anki's "current deck", exactly as tapping it in the app would. Media isn't synced: images and audio read as `[image]` and `[audio]`.

### Anki sync quirk worth knowing

If a review happens in the same millisecond as the previous sync, the collection's modified time equals its last-sync time. Anki then decides there's nothing to push and still reports success. Humans never trigger this, but a server can, and `tests/e2e.py` reproduces it. `rate_card` waits until the clock has passed the last-sync time, then confirms the revlog entry got a server USN.

## Deploy your own

1. `python scripts/vendor_anki.py`. This downloads the official anki Linux wheel, checks its PyPI hash and that its binary needs glibc ≤ 2.34, and relabels it `manylinux_2_34` so it installs on Vercel (Amazon Linux 2023). The result is committed in `vendor/`.
2. `vercel deploy --prod`, with an `ANKI_VOICE_SECRET` environment variable set to `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`.

Changing the secret invalidates every existing link.

## Testing

```sh
uv venv --python 3.12 .venv && uv pip install -r requirements.txt uvicorn httpx
# official sync server stands in for AnkiWeb
SYNC_USER1=friend@example.com:pw123 SYNC_BASE=/tmp/av/sync SYNC_PORT=8091 .venv/bin/python -m anki.syncserver &
.venv/bin/python tests/seed.py /tmp/av/phone http://127.0.0.1:8091/ friend@example.com pw123
ANKI_VOICE_SECRET=$(.venv/bin/python -c "from cryptography.fernet import Fernet;print(Fernet.generate_key().decode())") \
  ANKI_VOICE_DATA=/tmp/av/app .venv/bin/uvicorn main:app --port 8092 &
.venv/bin/python tests/e2e.py http://127.0.0.1:8092 http://127.0.0.1:8091/ friend@example.com pw123 /tmp/av/phone
```

The end-to-end test covers login, the MCP handshake, the review loop, idempotent retries, a phone review racing the server, and 12 rapid ratings that must all reach the "phone".

## License

MIT
