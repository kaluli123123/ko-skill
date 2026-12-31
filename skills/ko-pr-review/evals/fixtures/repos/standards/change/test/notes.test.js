const test = require('node:test'); const assert = require('node:assert');
const { createNoteApi } = require('../src/api/notes'); const { createNoteService } = require('../src/services/notes');
function setup() {
  const store = new Map([['n1', { ownerId: 'u1', title: 'A' }]]); const log = [];
  const service = createNoteService({ store, audit: (...entry) => log.push(entry) });
  return { store, log, api: createNoteApi({ service, store }) };
}
test('renames', () => { const { store, log, api } = setup(); api.rename({ id: 'u1' }, 'n1', ' B '); assert.equal(store.get('n1').title, 'B'); assert.deepEqual(log, [['note.rename', 'n1']]); });
test('pins and unpins', () => { const { store, api } = setup(); api.pin({ id: 'u1' }, 'n1', true); assert.equal(store.get('n1').pinned, true); api.pin({ id: 'u1' }, 'n1', false); assert.equal(store.get('n1').pinned, false); });
test('rejects other users and bad input', () => { const { api } = setup(); assert.throws(() => api.pin({ id: 'u2' }, 'n1', true)); assert.throws(() => api.pin({ id: 'u1' }, 'n1', 'yes')); });
