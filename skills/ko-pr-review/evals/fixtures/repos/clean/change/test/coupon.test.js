const test = require('node:test'); const assert = require('node:assert');
const { normalizeCoupon } = require('../coupon');
test('ignores case', () => assert.equal(normalizeCoupon('ab12cd'), 'AB12CD'));
test('ignores spaces and hyphens anywhere', () => assert.equal(normalizeCoupon(' ab-12 cd '), 'AB12CD'));
