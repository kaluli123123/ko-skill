const test = require('node:test'); const assert = require('node:assert');
const { checkUpload } = require('../src/upload');
test('allows small files and rejects large ones', () => { assert.equal(checkUpload(1024).ok, true); assert.equal(checkUpload(50 * 1024 * 1024).ok, false); });
