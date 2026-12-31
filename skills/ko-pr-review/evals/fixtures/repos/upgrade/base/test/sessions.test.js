const test = require('node:test'); const assert = require('node:assert');
const { createSessions } = require('../sessions');
test('stores and returns a session', () => { const s = createSessions(); s.set('t1', { user: 7 }); assert.deepEqual(s.get('t1'), { user: 7 }); });
