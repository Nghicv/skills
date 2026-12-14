"use client"

import { Button } from "@/shared/ui/button"
import { ErrorState } from "@/shared/ui/error-state"
import { useCreateNote } from "../hooks/use-create-note"

export function NoteForm() {
  const { submit, pending, error } = useCreateNote()
  return (
    <form action={submit}>
      <label htmlFor="note-text">New note</label>
      <input id="note-text" name="text" maxLength={500} required />
      <Button type="submit" disabled={pending}>
        Add
      </Button>
      {error ? <ErrorState message={error} /> : null}
    </form>
  )
}
