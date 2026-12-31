const test = require('node:test'); const assert = require('node:assert');
const { createLimiter } = require('../rate');
test('blocks after the limit', () => { const allow = createLimiter({ limit: 2, windowMs: 1000, now: () => 0 }); allow('a'); allow('a'); assert.equal(allow('a'), false); });
