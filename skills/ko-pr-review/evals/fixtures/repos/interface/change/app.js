const list = document.getElementById('list');
const addRow = (n) => { const li = document.createElement('li'); li.textContent = n.title; list.append(li); };
fetch('/api/notes').then((r) => r.json()).then((notes) => notes.forEach(addRow));
document.getElementById('add').addEventListener('submit', async (e) => {
  e.preventDefault();
  const button = document.getElementById('save'); button.disabled = true;
  try {
    const r = await fetch('/api/notes', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ title: document.getElementById('title').value }) });
    if (!r.ok) throw new Error('save failed');
    addRow(await r.json()); e.target.reset();
  } catch { alert('The note was not saved. Try again.'); } finally { button.disabled = false; }
});
