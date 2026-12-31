// Coupon codes are printed in capitals; customers may type spaces or hyphens.
const normalizeCoupon = (s) => s.replace(/[\s-]/g, '').toUpperCase();
module.exports = { normalizeCoupon };
