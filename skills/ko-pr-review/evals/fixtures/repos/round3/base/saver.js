class Saver {
  constructor(api) { this.api = api; this.saving = false; this.error = null; }
  async save(doc, signal) {
    this.saving = true; this.error = null;
    const r = await this.api.put(doc, signal);
    this.saving = false;
    return r;
  }
}
module.exports = { Saver };
