const test = require('node:test'); const assert = require('node:assert');
const { Queue } = require('../src/queue');
test.skip('keeps an item when sending fails', async () => {
  const q = new Queue(async () => { throw new Error('offline'); }); q.add('a');
  await assert.rejects(q.flush()); assert.deepEqual(q.items, ['a']);
});
