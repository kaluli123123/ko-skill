const { AppError } = require('../errors');
function createNoteApi({ service }) {
  return {
    rename(user, noteId, title) {
      if (typeof title !== 'string' || !title.trim()) throw new AppError('TITLE_REQUIRED', '标题不能为空');
      service.rename(user, noteId, title.trim());
    },
  };
}
module.exports = { createNoteApi };
