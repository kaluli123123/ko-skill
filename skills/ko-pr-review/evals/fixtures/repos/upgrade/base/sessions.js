const LRU = require('lru-cache');
// Sessions end after 15 minutes without a new login.
const createSessions = () => new LRU({ max: 5000, maxAge: 15 * 60 * 1000 });
module.exports = { createSessions };
