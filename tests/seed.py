"""Seed a test collection and upload it to a sync server.

Plays the role of the friend's phone/desktop: it owns the "real" collection.
Usage: python tests/seed.py <dir> <endpoint> <user> <password>
"""
import os
import sys

from anki.collection import Collection
from anki.sync_pb2 import SyncCollectionResponse as R

d, endpoint, user, pw = sys.argv[1:5]
os.makedirs(d, exist_ok=True)
col = Collection(os.path.join(d, "collection.anki2"))

if col.card_count() == 0:
    basic = col.models.by_name("Basic")
    for deck_name, cards in {
        "Physics": [
            ("What is Newton's second law?", "F = ma"),
            ("Kinetic energy formula", r"\(KE = \frac{1}{2} m v^2\)"),
            ("<b>Units</b> of force?", "Newtons (kg&middot;m/s<sup>2</sup>)"),
        ],
        "Physics::Waves": [("Speed of a wave", r"\(v = f \lambda\)")],
        "Spanish": [("perro", "dog"), ("gato", "cat")],
    }.items():
        did = col.decks.id(deck_name)
        for front, back in cards:
            note = col.new_note(basic)
            note["Front"], note["Back"] = front, back
            col.add_note(note, did)

auth = col.sync_login(user, pw, endpoint)
out = col.sync_collection(auth, False)
print("required:", R.ChangesRequired.Name(out.required))
if out.required in (R.FULL_UPLOAD, R.FULL_SYNC):
    col.close_for_full_sync()
    col.full_upload_or_download(auth=auth, server_usn=out.server_media_usn, upload=True)
    col.reopen(after_full_sync=True)
    print("uploaded")
print("cards:", col.card_count())
col.close()
