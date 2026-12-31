// The only code that changes note.trashed.
function createTrash({ notes, audit }) {
  function owned(user, noteId) {
    const note = notes.get(noteId);
    if (!note || note.ownerId !== user.id) throw new Error('note not found');
    return note;
  }
  return {
    moveToTrash(user, noteId) { owned(user, noteId).trashed = true; audit('note.trash', noteId); },
    restore(user, noteId) { owned(user, noteId).trashed = false; audit('note.restore', noteId); },
  };
}
module.exports = { createTrash };
