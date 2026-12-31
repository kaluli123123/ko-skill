const { AppError } = require('../errors');
function createNoteApi({ service, store }) {
  return {
    rename(user, noteId, title) {
      if (typeof title !== 'string' || !title.trim()) throw new AppError('TITLE_REQUIRED', '标题不能为空');
      service.rename(user, noteId, title.trim());
    },
    pin(user, noteId, pinned) {
      if (typeof pinned !== "boolean") throw new AppError("PINNED_INVALID", "置顶状态无效");
      const note = store.get(noteId);
      if (!note || note.ownerId !== user.id) throw new Error("找不到笔记");
      note.pinned = pinned; store.set(noteId, note);
    },
  };
}
module.exports = { createNoteApi };
