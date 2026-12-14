import { connection } from "next/server"
import { EmptyState } from "@/shared/ui/empty-state"
import { ErrorState } from "@/shared/ui/error-state"
import { notesApi } from "../api/notes-api"
import { describeNoteError } from "../model/note-errors"
import { NoteItem } from "./note-item"

export async function NotesList() {
  await connection()
  const result = await notesApi.list()
  if (!result.ok) return <ErrorState message={describeNoteError(result.error)} />
  if (result.value.length === 0) return <EmptyState title="No notes yet" />
  return (
    <ul>
      {result.value.map((note) => (
        <NoteItem key={note.id} note={note} />
      ))}
    </ul>
  )
}
