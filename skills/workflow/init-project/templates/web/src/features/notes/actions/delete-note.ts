"use server"

import { updateTag } from "next/cache"
import { notesApi, notesTag } from "../api/notes-api"
import { describeNoteError } from "../model/note-errors"

export async function deleteNote(id: string): Promise<void> {
  const result = await notesApi.remove(id)
  if (!result.ok && result.error.kind !== "not_found") throw new Error(describeNoteError(result.error))
  updateTag(notesTag)
}
