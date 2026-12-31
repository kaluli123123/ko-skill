const list = document.getElementById('list');
const addRow = (n) => { const li = document.createElement('li'); li.textContent = n.title; list.append(li); };
fetch('/api/notes').then((r) => r.json()).then((notes) => notes.forEach(addRow));
