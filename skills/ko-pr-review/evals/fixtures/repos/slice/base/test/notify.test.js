const test = require('node:test'); const assert = require('node:assert');
const { createNotifier } = require('../notify');
function setup(now) {
  const sent = []; const jobs = [];
  const notify = createNotifier({ deliver: (id, m) => sent.push([id, m.kind]), schedule: (wait, job) => jobs.push({ wait, job }), minuteOfDay: () => now });
  return { sent, jobs, notify };
}
test('delivers at once', () => { const s = setup(600); s.notify({ id: 'u1', quiet: null }, { kind: 'comment' }); assert.deepEqual(s.sent, [['u1', 'comment']]); });
