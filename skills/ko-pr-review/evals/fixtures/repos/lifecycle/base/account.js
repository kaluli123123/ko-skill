// sessions: Map of session id to user id.
function createAccounts({ sessions, audit }) {
  return {
    close(user) {
      user.closed = true;
      for (const [id, userId] of sessions) if (userId === user.id) sessions.delete(id);
      audit('account.close', user.id);
    },
    reopen(user) { user.closed = false; audit('account.reopen', user.id); },
  };
}
module.exports = { createAccounts };
