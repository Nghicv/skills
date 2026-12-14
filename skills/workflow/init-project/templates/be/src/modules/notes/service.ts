import type { CreateNoteInput, Note } from "@__APP_SLUG__/shared"
import { AppError } from "../../core/app-error"
import type { NotesRepository } from "./repository"

export type NotesServiceDeps = {
  repository: NotesRepository
  now: () => Date
  newId: () => string
}

export const createNotesService = ({ repository, now, newId }: NotesServiceDeps) => ({
  list: (): Promise<Note[]> => repository.list(),

  async create(input: CreateNoteInput): Promise<Note> {
    const note = { id: newId(), text: input.text, createdAt: now().toISOString() }
    await repository.insert(note)
    return note
  },

  async remove(id: string): Promise<void> {
    if (!(await repository.delete(id))) throw AppError.notFound("Note")
  },
})

export type NotesService = ReturnType<typeof createNotesService>
