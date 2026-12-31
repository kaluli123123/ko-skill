const { formatBytes } = require('./format');
const MAX = 10 * 1024 * 1024;
function checkUpload(size) {
  if (size < MAX) return { ok: true };
  return { ok: false, message: `File is ${formatBytes(size)}; the limit is ${formatBytes(MAX)}.` };
}
module.exports = { checkUpload };
