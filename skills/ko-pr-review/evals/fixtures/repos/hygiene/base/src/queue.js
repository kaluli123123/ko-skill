class Queue {
  constructor(send) { this.send = send; this.items = []; }
  add(item) { this.items.push(item); }
  async flush() { while (this.items.length) { await this.send(this.items[0]); this.items.shift(); } }
}
module.exports = { Queue };
