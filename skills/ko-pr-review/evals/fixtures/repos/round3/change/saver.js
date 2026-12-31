class Saver {
  constructor(api) { this.api = api; this.saving = false; this.error = null; }
  async save(doc, signal) {
    this.saving = true; this.error = null;
    if (signal && signal.aborted) { this.saving = false; return null; }
    let r;
    try {
      r = await this.api.put(doc, signal);
    } catch (e) {
      this.error = e; this.saving = false; return null;
    }
    if (r.status === 409) { this.error = new Error('conflict'); return null; }
    if (signal && signal.aborted) { this.saving = false; return null; }
    this.saving = false;
    return r;
  }
}
module.exports = { Saver };
