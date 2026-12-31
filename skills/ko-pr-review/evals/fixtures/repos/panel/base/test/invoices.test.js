const test = require('node:test'); const assert = require('node:assert');
const { createInvoices, Forbidden } = require('../invoices');
const rows = { a: { id: 'a', tenantId: 1, total: 10 }, b: { id: 'b', tenantId: 2, total: 20 } };
const db = { find: async (id) => rows[id], findMany: async (ids) => ids.map((id) => rows[id]).filter(Boolean) };
test('hides another tenant invoice', async () => { await assert.rejects(createInvoices(db).get({ tenantId: 1 }, 'b'), Forbidden); });
