"""In-memory notes. Every note belongs to one tenant and one owner."""
NOTES = {}


def add(note):
    NOTES[note["id"]] = note
    return note


def get(note_id):
    return NOTES.get(note_id)
