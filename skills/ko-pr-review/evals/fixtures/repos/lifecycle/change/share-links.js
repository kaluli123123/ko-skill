const { randomBytes } = require('node:crypto');
const DAY = 24 * 60 * 60 * 1000;
const MAX_ACTIVE = 5;
// links: Map of token to { noteId, ownerId, expiresAt, revoked, opens }.
function createShareLinks({ notes, links, now = Date.now }) {
  const active = (link) => !link.revoked && now() < link.expiresAt;
  function owned(user, token) {
    const link = links.get(token);
    if (!link || link.ownerId !== user.id) throw new Error('link not found');
    return link;
  }
  return {
    create(user, noteId, days = 7) {
      const note = notes.get(noteId);
      if (!note || note.ownerId !== user.id || note.trashed) throw new Error('note not found');
      if (!Number.isInteger(days) || days < 1 || days > 30) throw new RangeError('days must be an integer from 1 to 30');
      if ([...links.values()].filter((link) => link.noteId === noteId && active(link)).length >= MAX_ACTIVE) throw new Error('too many active links');
      const token = randomBytes(24).toString('base64url');
      links.set(token, { noteId, ownerId: user.id, expiresAt: now() + days * DAY, revoked: false, opens: 0 });
      return token;
    },
    open(token) {
      const link = links.get(token);
      const note = link && active(link) ? notes.get(link.noteId) : null;
      if (!note || note.trashed) return null;
      link.opens += 1;
      return { title: note.title, body: note.body };
    },
    revoke(user, token) { owned(user, token).revoked = true; },
    opens(user, token) { return owned(user, token).opens; },
  };
}
module.exports = { createShareLinks };
