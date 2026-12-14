import { z } from "zod"

export const noteSchema = z.object({
  id: z.string(),
  text: z.string().min(1).max(500),
  createdAt: z.iso.datetime(),
})

export const notesSchema = z.array(noteSchema)

export const createNoteInputSchema = z.object({
  text: z.string().trim().min(1).max(500),
})

export type Note = z.infer<typeof noteSchema>
export type CreateNoteInput = z.infer<typeof createNoteInputSchema>
