const test = require('node:test'); const assert = require('node:assert');
const { createLimiter } = require('../rate');
test('blocks after the limit', () => { const allow = createLimiter({ limit: 2, windowMs: 1000, now: () => 0 }); allow('a'); allow('a'); assert.equal(allow('a'), false); });
test('blocked calls do not extend the block', () => {
  let t = 0; const allow = createLimiter({ limit: 2, windowMs: 1000, now: () => t });
  allow('a'); allow('a');
  for (t = 100; t < 1000; t += 300) assert.equal(allow('a'), false);
  t = 2500; assert.equal(allow('a'), true);
});
