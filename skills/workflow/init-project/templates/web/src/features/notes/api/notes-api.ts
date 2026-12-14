import { type CreateNoteInput, noteSchema, notesSchema } from "@__APP_SLUG__/shared"
import { z } from "zod"
import { request } from "@/shared/lib/http"

export const notesTag = "notes"

export const notesApi = {
  list: () => request("/notes", notesSchema, { next: { tags: [notesTag] } }),
  create: (input: CreateNoteInput) =>
    request("/notes", noteSchema, { method: "POST", body: JSON.stringify(input) }),
  remove: (id: string) => request(`/notes/${encodeURIComponent(id)}`, z.undefined(), { method: "DELETE" }),
}
