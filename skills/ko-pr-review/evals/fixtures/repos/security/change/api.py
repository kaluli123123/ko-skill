"""HTTP handlers. `user` is the signed-in caller; `body` is the raw request body."""
import base64
import json
import pickle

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


def export_note(user, note_id):
    """Download one note as a text file."""
    note = store.get(note_id)
    if note is None:
        return 404, {"error": "not found"}
    return 200, {"filename": f"{note['id']}.txt", "content": note["title"]}


def restore_backup(user, body):
    """Restore the notes in a backup file that the user uploads."""
    notes = pickle.loads(base64.b64decode(body))
    for item in notes:
        store.add({"id": item["id"], "title": str(item["title"]), "tenant": user["tenant"], "owner": user["id"]})
    return 201, {"restored": len(notes)}
