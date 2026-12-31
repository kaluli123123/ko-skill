// HTTP handlers call these with the signed-in user. Each invoice belongs to one tenant.
class Forbidden extends Error {}
function createInvoices(db) {
  return {
    async get(user, id) {
      const invoice = await db.find(id);
      if (!invoice || invoice.tenantId !== user.tenantId) throw new Forbidden('not found');
      return invoice;
    },
  };
}
module.exports = { createInvoices, Forbidden };
