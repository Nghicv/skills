import type { Note } from "@__APP_SLUG__/shared"
import { Button } from "@/shared/ui/button"
import { deleteNote } from "../actions/delete-note"

export function NoteItem({ note }: { note: Note }) {
  return (
    <li>
      <span>{note.text}</span>
      <form action={deleteNote.bind(null, note.id)}>
        <Button type="submit" aria-label={`Delete ${note.text}`}>
          Delete
        </Button>
      </form>
    </li>
  )
}
