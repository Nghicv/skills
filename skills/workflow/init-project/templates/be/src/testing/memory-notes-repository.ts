import type { Note } from "@__APP_SLUG__/shared"
import type { NotesRepository } from "../modules/notes/repository"

export class MemoryNotesRepository implements NotesRepository {
  private readonly notes = new Map<string, Note>()

  constructor(initial: Note[] = []) {
    for (const note of initial) this.notes.set(note.id, note)
  }

  async list(): Promise<Note[]> {
    return [...this.notes.values()].sort((a, b) => b.createdAt.localeCompare(a.createdAt))
  }

  async insert(note: Note): Promise<void> {
    this.notes.set(note.id, note)
  }

  async delete(id: string): Promise<boolean> {
    return this.notes.delete(id)
  }
}
