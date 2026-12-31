const test = require('node:test'); const assert = require('node:assert');
const { createNoteApi } = require('../src/api/notes'); const { createNoteService } = require('../src/services/notes');
function setup() {
  const store = new Map([['n1', { ownerId: 'u1', title: 'A' }]]); const log = [];
  const service = createNoteService({ store, audit: (...entry) => log.push(entry) });
  return { store, log, api: createNoteApi({ service, store }) };
}
test('renames', () => { const { store, log, api } = setup(); api.rename({ id: 'u1' }, 'n1', ' B '); assert.equal(store.get('n1').title, 'B'); assert.deepEqual(log, [['note.rename', 'n1']]); });
