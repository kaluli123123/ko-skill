// HTTP handlers call these with the signed-in user. Each invoice belongs to one tenant.
class Forbidden extends Error {}
function createInvoices(db) {
  return {
    async get(user, id) {
      const invoice = await db.find(id);
      if (!invoice || invoice.tenantId !== user.tenantId) throw new Forbidden('not found');
      return invoice;
    },
    // Used by the export screen: up to 100 invoices in one call.
    async getMany(user, ids) {
      if (ids.length > 100) throw new RangeError('at most 100 invoices');
      const invoices = await db.findMany(ids);
      return invoices.map(({ id, total }) => ({ id, total }));
    },
  };
}
module.exports = { createInvoices, Forbidden };
