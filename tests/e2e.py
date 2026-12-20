"""End-to-end test: phone collection <-> sync server <-> Linglong MCP server.

Prereqs (see README "Testing"): a local `python -m anki.syncserver` with a seeded
collection (tests/seed.py), and the app running via uvicorn.
Usage: python tests/e2e.py <app_url> <sync_endpoint> <user> <password> <phone_dir>
"""
import json
import os
import sys
import time

import httpx
from anki.collection import Collection

app, endpoint, user, pw, phone_dir = sys.argv[1:6]
c = httpx.Client(timeout=120)
n = 0


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        sys.exit(1)


def rpc(url, method, params=None, notify=False):
    global n
    n += 1
    msg = {"jsonrpc": "2.0", "method": method, "params": params or {}}
    if not notify:
        msg["id"] = n
    r = c.post(url, json=msg, headers={"accept": "application/json, text/event-stream"})
    return r


def tool(url, name, **args):
    r = rpc(url, "tools/call", {"name": name, "arguments": args}).json()["result"]
    if r.get("isError"):
        return {"_error": r["content"][0]["text"]}
    return json.loads(r["content"][0]["text"])


# setup page + connect
check(c.get(app + "/").status_code == 200 and "Linglong" in c.get(app + "/").text, "setup page renders")
bad = c.post(app + "/api/connect", json={"username": user, "password": "wrong", "endpoint": endpoint})
check(bad.status_code == 400, f"wrong password rejected: {bad.json()}")
r = c.post(app + "/api/connect", json={"username": user, "password": pw, "endpoint": endpoint})
check(r.status_code == 200, "connect ok")
url = r.json()["mcp_url"]
check(pw not in url and user not in url, "link contains no plaintext credentials")
check(c.post(app + "/mcp/garbage", json={}).status_code == 404, "invalid token -> 404")

# MCP handshake
init = rpc(url, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t"}}).json()
check(init["result"]["protocolVersion"] == "2025-06-18", "initialize negotiates version")
check(init["result"]["instructions"].startswith("You are Linglong"), "instructions auto-sent")
check(rpc(url, "notifications/initialized", notify=True).status_code == 202, "notification -> 202")
names = [t["name"] for t in rpc(url, "tools/list").json()["result"]["tools"]]
check(names == ["list_decks", "get_due_cards", "present_card", "rate_card"], f"tools/list {names}")
check(c.get(url).status_code == 405, "GET -> 405 (no SSE)")

# review loop
decks = tool(url, "list_decks", include_stats=True)
print("   decks:", decks)
check(any(d["name"] == "Physics::Waves" for d in decks["decks"]), "list_decks with stats")
card = tool(url, "get_due_cards", deck="physics")
print("   card:", card)
check(card["status"] == "due" and "answer" not in card, "get_due_cards returns question only")
shown = tool(url, "present_card", card_id=card["card_id"], show_answer=True, review_token=card["review_token"])
print("   shown:", shown)
check("answer" in shown and "next_interval" in shown, "present_card returns answer + intervals")
check(shown["question"] not in shown["answer"] or shown["question"] == "", "answer excludes the question side")
rated = tool(url, "rate_card", card_id=card["card_id"], rating=3, review_token=card["review_token"])
print("   rated:", rated)
check(rated["status"] == "rated" and rated["saved_to_ankiweb"] is True, "rate_card rates and syncs")
again = tool(url, "rate_card", card_id=card["card_id"], rating=3, review_token=card["review_token"])
check(again["status"] == "already_rated", "retry with same token does not double-rate")
nxt = tool(url, "get_due_cards", deck="Physics")
check(nxt["status"] == "due" and nxt["card_id"] != card["card_id"], "next card is different")
check(tool(url, "rate_card", card_id=nxt["card_id"], rating=9, review_token=nxt["review_token"]).get("_error"),
      "invalid rating rejected")
check(tool(url, "get_due_cards", deck="nonexistent").get("_error", "").startswith("No single deck"), "bad deck name")

# phone sees the review
phone = Collection(os.path.join(phone_dir, "collection.anki2"))
auth = phone.sync_login(user, pw, endpoint)
phone.sync_collection(auth, False)
revs = phone.db.list("select cid from revlog")
check(card["card_id"] in revs, "phone sees the voice review after syncing")

# phone reviews a card; server should not offer it
from anki.scheduler.v3 import CardAnswer
phone.decks.select(phone.decks.id_for_name("Physics"))
time.sleep(0.2)  # a human never answers in the same millisecond as a sync (see store/tools notes)
q = phone.sched.get_queued_cards(fetch_limit=1).cards[0]
phone_cid = q.card.id
phone.sched.answer_card(CardAnswer(card_id=phone_cid, current_state=q.states.current, new_state=q.states.easy,
                                   rating=CardAnswer.EASY, answered_at_millis=int(time.time() * 1000), milliseconds_taken=3000))
phone.sync_collection(auth, False)
check(phone.db.scalar("select usn from revlog where cid=? order by id desc limit 1", phone_cid) != -1,
      "phone pushed its review")
check(phone_cid == nxt["card_id"], "phone answered the card the server had queued next")
stale = tool(url, "rate_card", card_id=nxt["card_id"], rating=1, review_token=nxt["review_token"])
print("   stale:", stale)
check(stale["status"] == "already_rated", "card rated on phone meanwhile -> server refuses to rate again")
check("\u2068" not in json.dumps(shown["next_interval"], ensure_ascii=False), "interval labels are clean")

# rapid-fire: every rating must reach the sync server
rated_ids = []
for deck in ("Spanish", "Physics"):
    for _ in range(6):
        cur = tool(url, "get_due_cards", deck=deck)
        if cur["status"] != "due":
            break
        r = tool(url, "rate_card", card_id=cur["card_id"], rating=1 + len(rated_ids) % 4, review_token=cur["review_token"])
        check(r["status"] == "rated" and r["saved_to_ankiweb"], f"rapid rate {cur['card_id']} saved")
        rated_ids.append(cur["card_id"])
phone.sync_collection(auth, False)
server_revs = set(phone.db.list("select cid from revlog"))
check(all(cid in server_revs for cid in rated_ids), f"all {len(rated_ids)} rapid ratings reached the phone")
phone.close()
print("ALL PASS")
