export function NotePage({ note, api }) {
  return (
    <main>
      <h1>{note.title}</h1>
      <p>Shared as {note.title}</p>
      <button onClick={() => api.exportNote(note.id)}>Download</button>
    </main>
  );
}
