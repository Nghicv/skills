import { NoteForm, NotesList } from "@/features/notes"

export default function NotesPage() {
  return (
    <main>
      <h1>Notes</h1>
      <NoteForm />
      <NotesList />
    </main>
  )
}
