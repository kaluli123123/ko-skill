const test = require('node:test'); const assert = require('node:assert');
const { createNotifier } = require('../notify');
function setup(now) {
  const sent = []; const jobs = [];
  const notify = createNotifier({ deliver: (id, m) => sent.push([id, m.kind]), schedule: (wait, job) => jobs.push({ wait, job }), minuteOfDay: () => now });
  return { sent, jobs, notify };
}
test('delivers at once', () => { const s = setup(600); s.notify({ id: 'u1', quiet: null }, { kind: 'comment' }); assert.deepEqual(s.sent, [['u1', 'comment']]); });
const night = { start: '22:00', end: '07:00' };
for (const [name, quiet, now, wait] of [
  ['before midnight', night, 1380, 480], ['after midnight', night, 60, 360], ['at the start', night, 1320, 540],
  ['at the end', night, 420, 0], ['outside', night, 720, 0],
  ['same-day start', { start: '12:00', end: '14:00' }, 720, 120], ['same-day end', { start: '12:00', end: '14:00' }, 840, 0],
  ['equal times mean off', { start: '08:00', end: '08:00' }, 480, 0],
]) test(`quiet hours: ${name}`, () => {
  const s = setup(now); s.notify({ id: 'u1', quiet }, { kind: 'comment' });
  assert.deepEqual(s.jobs.map((j) => j.wait), wait ? [wait] : []);
  assert.equal(s.sent.length, wait ? 0 : 1);
  s.jobs.forEach((j) => j.job()); assert.deepEqual(s.sent, [['u1', 'comment']]);
});
test('security alerts ignore quiet hours', () => { const s = setup(1380); s.notify({ id: 'u1', quiet: night }, { kind: 'security' }); assert.deepEqual(s.sent, [['u1', 'security']]); assert.equal(s.jobs.length, 0); });
