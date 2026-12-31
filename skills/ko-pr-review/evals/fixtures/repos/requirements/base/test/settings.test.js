const test = require('node:test'); const assert = require('node:assert');
const { setQuietHours } = require('../settings');
test('stores valid times and clears', () => { const u = {}; setQuietHours(u, { start: '22:00', end: '07:00' }); assert.deepEqual(u.quiet, { start: '22:00', end: '07:00' }); setQuietHours(u, null); assert.equal(u.quiet, null); });
test('rejects invalid times', () => { const u = {}; assert.throws(() => setQuietHours(u, { start: '24:00', end: '07:00' }), RangeError); });
