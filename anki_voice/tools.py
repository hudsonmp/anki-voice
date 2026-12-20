"""MCP tools. Names match the review prompt: list_decks, get_due_cards, present_card, rate_card."""
from __future__ import annotations

import re
import time
from typing import Any

import anki.collection  # noqa: F401  (must load before anki.cards: circular import in anki)
from anki.cards import Card
from anki.scheduler.v3 import CardAnswer
from bs4 import BeautifulSoup

from .store import UserCollection, UserError

RATINGS = {1: "Again", 2: "Hard", 3: "Good", 4: "Easy"}
RATING_ENUM = {1: CardAnswer.AGAIN, 2: CardAnswer.HARD, 3: CardAnswer.GOOD, 4: CardAnswer.EASY}
MAX_TEXT = 4000

TOOLS: list[dict[str, Any]] = [
    {
        "name": "list_decks",
        "description": "List the user's Anki decks. Call only when the active deck is unknown.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "include_stats": {
                    "type": "boolean",
                    "description": "Include due counts (new, learning, review) per deck.",
                    "default": False,
                }
            },
            "additionalProperties": False,
        },
        "annotations": {"title": "List decks", "readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "get_due_cards",
        "description": (
            "Get the next due card in Anki's native scheduler order. Returns the question only, never "
            "the answer, plus a review_token to pass to present_card and rate_card. Do not call again "
            "until the current card has been rated."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "deck": {
                    "type": "string",
                    "description": "Deck name (e.g. 'Physics' or 'Physics::Waves'). Omit to use the current deck.",
                }
            },
            "additionalProperties": False,
        },
        "annotations": {"title": "Next due card", "readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "present_card",
        "description": (
            "Show a card's stored answer for grading, after the user has answered aloud. Also returns "
            "the next interval for each rating."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "integer"},
                "show_answer": {"type": "boolean", "default": True},
                "review_token": {"type": "string", "description": "From get_due_cards."},
            },
            "required": ["card_id"],
            "additionalProperties": False,
        },
        "annotations": {"title": "Show answer", "readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "rate_card",
        "description": (
            "Record the user's CONFIRMED rating: 1 Again, 2 Hard, 3 Good, 4 Easy. Call exactly once per "
            "card, only after the user confirms. Pass the review_token from get_due_cards. Safe to repeat: "
            "a second call with the same token returns status 'already_rated' and changes nothing. Saves "
            "the review to AnkiWeb before returning."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "card_id": {"type": "integer"},
                "rating": {"type": "integer", "enum": [1, 2, 3, 4]},
                "review_token": {"type": "string"},
            },
            "required": ["card_id", "rating", "review_token"],
            "additionalProperties": False,
        },
        "annotations": {
            "title": "Rate card",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
]


# --- text --------------------------------------------------------------------

_SOUND = re.compile(r"\[sound:[^\]]*\]")
_ANSWER_SPLIT = re.compile(r"<hr[^>]*id=[\"']?answer[\"']?[^>]*>", re.I)


def to_speech_text(html: str) -> str:
    """Card HTML -> plain text. Keeps LaTeX source so the model can say it precisely."""
    html = _SOUND.sub(" [audio] ", html)
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["style", "script", "input"]):
        t.decompose()
    for img in soup.find_all("img"):
        img.replace_with(" [image] ")
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for t in soup.find_all("sup"):
        t.replace_with(f"^({t.get_text()})")
    for t in soup.find_all("sub"):
        t.replace_with(f"_({t.get_text()})")
    for t in soup.find_all(["div", "p", "li", "tr", "h1", "h2", "h3", "h4"]):
        t.insert_before("\n")
        t.append("\n")
    text = soup.get_text()
    lines = [re.sub(r"[ \t ]+", " ", ln).strip() for ln in text.splitlines()]
    text = "\n".join(ln for ln in lines if ln)
    return text[:MAX_TEXT]


def _answer_only(card: Card) -> str:
    parts = _ANSWER_SPLIT.split(card.answer(), maxsplit=1)
    return parts[-1]


# --- helpers -----------------------------------------------------------------

def _now_ms() -> int:
    return int(time.time() * 1000)


def _token(card: Card) -> str:
    # reps changes every time a card is answered, so a stale token cannot rate twice.
    return f"{card.id}.{card.reps}.{_now_ms()}"


def _parse_token(token: str, card_id: int) -> tuple[int, int]:
    try:
        cid, reps, shown = (int(x) for x in token.split("."))
    except ValueError as e:
        raise UserError("review_token is malformed; call get_due_cards again.") from e
    if cid != card_id:
        raise UserError("review_token belongs to a different card.")
    return reps, shown


def _resolve_deck(col, name: str) -> int:
    decks = list(col.decks.all_names_and_ids(include_filtered=True))
    want = name.strip().lower()
    exact = [d for d in decks if d.name.lower() == want]
    if exact:
        return exact[0].id
    leaf = [d for d in decks if d.name.split("::")[-1].lower() == want]
    if len(leaf) == 1:
        return leaf[0].id
    partial = [d for d in decks if want in d.name.lower()]
    if len(partial) == 1:
        return partial[0].id
    options = ", ".join(d.name for d in (leaf or partial or decks)[:15])
    raise UserError(f"No single deck matches '{name}'. Options: {options}")


def _labels(col, states) -> list[str]:
    # Anki wraps numbers in Unicode bidi isolates (U+2068/U+2069); strip them for speech.
    return [re.sub("[⁦-⁩]", "", s) for s in col.sched.describe_next_states(states)]


def _wait_past_last_sync(col, margin_ms: int = 50, max_wait_s: float = 2.0) -> None:
    ls = col.db.scalar("select ls from col") or 0
    deadline = time.time() + max_wait_s
    while _now_ms() <= ls + margin_ms and time.time() < deadline:
        time.sleep(0.01)


def _review_unsynced(col, card_id: int) -> bool:
    usn = col.db.scalar("select usn from revlog where cid = ? order by id desc limit 1", card_id)
    return usn == -1


def _counts(q) -> dict[str, int]:
    return {"new": q.new_count, "learning": q.learning_count, "review": q.review_count}


# --- tools -------------------------------------------------------------------

def list_decks(u: UserCollection, include_stats: bool = False) -> dict:
    u.sync()
    col = u.col
    if not include_stats:
        return {"decks": [d.name for d in col.decks.all_names_and_ids(include_filtered=True)]}
    out = []

    def walk(node, prefix=""):
        for child in node.children:
            name = f"{prefix}{child.name}"
            out.append(
                {
                    "name": name,
                    "new": child.new_count,
                    "learning": child.learn_count,
                    "review": child.review_count,
                }
            )
            walk(child, name + "::")

    walk(col.sched.deck_due_tree())
    return {"decks": out}


def get_due_cards(u: UserCollection, deck: str | None = None) -> dict:
    u.sync()
    col = u.col
    if deck:
        col.decks.select(_resolve_deck(col, deck))
    deck_name = col.decks.current()["name"]
    q = col.sched.get_queued_cards(fetch_limit=1)
    if not q.cards:
        return {"status": "done", "deck": deck_name, "counts": _counts(q)}
    card = Card(col)
    card._load_from_backend_card(q.cards[0].card)
    return {
        "status": "due",
        "deck": deck_name,
        "card_id": card.id,
        "question": to_speech_text(card.question()),
        "review_token": _token(card),
        "remaining": _counts(q),
    }


def present_card(
    u: UserCollection, card_id: int, show_answer: bool = True, review_token: str | None = None
) -> dict:
    u.sync()  # a cold server instance starts empty
    col = u.col
    try:
        card = col.get_card(card_id)
    except Exception as e:
        raise UserError(f"Card {card_id} not found.") from e
    out: dict[str, Any] = {
        "card_id": card.id,
        "question": to_speech_text(card.question()),
        "review_token": review_token or _token(card),
    }
    if show_answer:
        out["answer"] = to_speech_text(_answer_only(card))
        states = col._backend.get_scheduling_states(card.id)
        labels = _labels(col, states)
        out["next_interval"] = {RATINGS[i + 1]: lbl for i, lbl in enumerate(labels)}
    return out


def rate_card(u: UserCollection, card_id: int, rating: int, review_token: str) -> dict:
    if rating not in RATINGS:
        raise UserError("rating must be 1 (Again), 2 (Hard), 3 (Good) or 4 (Easy).")
    reps, shown_ms = _parse_token(review_token, card_id)
    u.sync(force=True)  # fresh state, so a review done on the phone meanwhile is seen
    col = u.col
    try:
        card = col.get_card(card_id)
    except Exception as e:
        raise UserError(f"Card {card_id} not found.") from e
    if card.reps != reps:
        return {
            "status": "already_rated",
            "card_id": card_id,
            "message": "This card was already rated with this token; nothing changed. Fetch the next card.",
        }
    states = col._backend.get_scheduling_states(card.id)
    labels = _labels(col, states)
    new_state = {1: states.again, 2: states.hard, 3: states.good, 4: states.easy}[rating]
    taken = max(1000, min(60000, _now_ms() - shown_ms))
    # Anki skips the push when the collection's mod time equals its last-sync time,
    # which happens if we answer in the same millisecond as the sync above
    # (reproduced in tests). Wait until our clock is clearly past last-sync.
    _wait_past_last_sync(col)
    col.sched.answer_card(
        CardAnswer(
            card_id=card.id,
            current_state=states.current,
            new_state=new_state,
            rating=RATING_ENUM[rating],
            answered_at_millis=_now_ms(),
            milliseconds_taken=taken,
        )
    )
    result: dict[str, Any] = {
        "status": "rated",
        "card_id": card_id,
        "rating": RATINGS[rating],
        "next_due_in": labels[rating - 1],
    }
    try:
        u.sync(force=True)
        if _review_unsynced(col, card.id):
            # Belt and braces: force the collection to look modified, then push again.
            col.db.execute("update col set mod = max(?, ls + 1)", _now_ms())
            u.sync(force=True)
        if _review_unsynced(col, card.id):
            raise UserError("AnkiWeb did not accept the review")
        result["saved_to_ankiweb"] = True
    except UserError as e:
        result["saved_to_ankiweb"] = False
        result["warning"] = f"Rated, but not yet saved to AnkiWeb: {e}. Do not rate this card again."
    q = col.sched.get_queued_cards(fetch_limit=1)
    result["remaining"] = _counts(q)
    return result


HANDLERS = {
    "list_decks": list_decks,
    "get_due_cards": get_due_cards,
    "present_card": present_card,
    "rate_card": rate_card,
}
