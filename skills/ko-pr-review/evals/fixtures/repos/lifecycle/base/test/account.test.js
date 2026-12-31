const test = require('node:test'); const assert = require('node:assert');
const { createAccounts } = require('../account'); const { createTrash } = require('../trash');
test('closing an account ends its sessions', () => {
  const sessions = new Map([['s1', 'u1'], ['s2', 'u2']]); const user = { id: 'u1' };
  createAccounts({ sessions, audit() {} }).close(user); assert.deepEqual([...sessions.keys()], ['s2']); assert.equal(user.closed, true);
});
test('trash and restore', () => {
  const notes = new Map([['n1', { ownerId: 'u1', trashed: false }]]); const trash = createTrash({ notes, audit() {} });
  trash.moveToTrash({ id: 'u1' }, 'n1'); assert.equal(notes.get('n1').trashed, true);
  trash.restore({ id: 'u1' }, 'n1'); assert.equal(notes.get('n1').trashed, false);
});
