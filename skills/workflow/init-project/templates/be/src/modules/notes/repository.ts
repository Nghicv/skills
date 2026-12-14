import type { Note } from "@__APP_SLUG__/shared"
import { desc, eq } from "drizzle-orm"
import type { Database } from "../../core/database"
import { notes } from "./table"

export interface NotesRepository {
  list(): Promise<Note[]>
  insert(note: Note): Promise<void>
  delete(id: string): Promise<boolean>
}

export class D1NotesRepository implements NotesRepository {
  constructor(private readonly db: Database) {}

  async list(): Promise<Note[]> {
    return this.db.select().from(notes).orderBy(desc(notes.createdAt))
  }

  async insert(note: Note): Promise<void> {
    await this.db.insert(notes).values(note)
  }

  async delete(id: string): Promise<boolean> {
    const deleted = await this.db.delete(notes).where(eq(notes.id, id)).returning({ id: notes.id })
    return deleted.length > 0
  }
}
