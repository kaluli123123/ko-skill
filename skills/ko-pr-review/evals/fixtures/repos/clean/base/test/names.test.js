const test = require('node:test'); const assert = require('node:assert');
const { normalizeLogin } = require('../names');
test('login ignores case and surrounding spaces', () => assert.equal(normalizeLogin(' Ann '), 'ann'));
