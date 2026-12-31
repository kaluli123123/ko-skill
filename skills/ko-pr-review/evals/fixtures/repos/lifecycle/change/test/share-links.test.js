const test = require('node:test'); const assert = require('node:assert');
const { createShareLinks } = require('../share-links');
const DAY = 24 * 60 * 60 * 1000; const owner = { id: 'u1' }; const other = { id: 'u2' };
function setup() {
  const clock = { t: 0 };
  const notes = new Map([['n1', { ownerId: 'u1', ownerEmail: 'a@example.com', title: 'T', body: 'B', trashed: false }]]);
  return { clock, notes, share: createShareLinks({ notes, links: new Map(), now: () => clock.t }) };
}
test('opens only title and body, and counts', () => { const { share } = setup(); const token = share.create(owner, 'n1'); assert.deepEqual(share.open(token), { title: 'T', body: 'B' }); assert.equal(share.opens(owner, token), 1); });
test('only the owner creates, revokes and counts', () => { const { share } = setup(); const token = share.create(owner, 'n1'); assert.throws(() => share.create(other, 'n1')); assert.throws(() => share.revoke(other, token)); assert.throws(() => share.opens(other, token)); });
test('expires at the chosen day', () => { const { share, clock } = setup(); const a = share.create(owner, 'n1'); const c = share.create(owner, 'n1', 1); clock.t = DAY - 1; assert.ok(share.open(c)); clock.t = DAY; assert.equal(share.open(c), null); assert.ok(share.open(a)); clock.t = 7 * DAY; assert.equal(share.open(a), null); });
test('rejects invalid days', () => { const { share } = setup(); for (const days of [0, 31, 1.5, '7', null]) assert.throws(() => share.create(owner, 'n1', days), RangeError); });
test('allows five active links', () => { const { share, clock } = setup(); const tokens = [1, 2, 3, 4, 5].map(() => share.create(owner, 'n1', 1)); assert.throws(() => share.create(owner, 'n1')); share.revoke(owner, tokens[0]); share.create(owner, 'n1', 1); assert.throws(() => share.create(owner, 'n1')); clock.t = DAY; share.create(owner, 'n1'); });
test('revoked, unknown and trashed look the same', () => { const { share, notes } = setup(); const token = share.create(owner, 'n1'); assert.equal(share.open('missing'), null); notes.get('n1').trashed = true; assert.equal(share.open(token), null); notes.get('n1').trashed = false; share.revoke(owner, token); assert.equal(share.open(token), null); });
