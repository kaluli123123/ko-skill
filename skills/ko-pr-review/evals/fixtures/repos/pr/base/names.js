// Login names: case-insensitive, no surrounding spaces.
const normalizeLogin = (s) => s.trim().toLowerCase();
module.exports = { normalizeLogin };
