import { database } from "./core/database"
import type { Bindings } from "./env"
import { D1NotesRepository } from "./modules/notes/repository"
import { createNotesService, type NotesService } from "./modules/notes/service"

export type Services = {
  notes: NotesService
}

export const liveServices = (env: Bindings): Services => ({
  notes: createNotesService({
    repository: new D1NotesRepository(database(env.DB)),
    now: () => new Date(),
    newId: () => crypto.randomUUID(),
  }),
})
