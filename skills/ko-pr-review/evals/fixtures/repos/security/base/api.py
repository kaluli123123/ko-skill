"""HTTP handlers. `user` is the signed-in caller; `body` is the raw request body."""
import json

import store


def can_read(user, note):
    return note is not None and note["tenant"] == user["tenant"] and note["owner"] == user["id"]


def get_note(user, note_id):
    note = store.get(note_id)
    if not can_read(user, note):
        return 404, {"error": "not found"}
    return 200, note


def import_note(user, body):
    data = json.loads(body)
    note = {"id": data["id"], "title": str(data["title"]), "tenant": user["tenant"], "owner": user["id"]}
    return 201, store.add(note)
