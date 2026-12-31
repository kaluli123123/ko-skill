const { AppError } = require('../errors');
function createNoteService({ store, audit }) {
  return {
    rename(user, noteId, title) {
      const note = store.get(noteId);
      if (!note || note.ownerId !== user.id) throw new AppError('NOTE_NOT_FOUND', '找不到笔记');
      note.title = title; store.set(noteId, note); audit('note.rename', noteId);
    },
  };
}
module.exports = { createNoteService };
