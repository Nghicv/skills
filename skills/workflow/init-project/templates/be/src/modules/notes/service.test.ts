import { describe, expect, it } from "vitest"
import { MemoryNotesRepository } from "../../testing/memory-notes-repository"
import { createNotesService } from "./service"

const service = (repository = new MemoryNotesRepository()) =>
  createNotesService({
    repository,
    now: () => new Date("2026-01-02T03:04:05Z"),
    newId: () => "n1",
  })

describe("notes service", () => {
  it("stamps a new note with the id and time it was created", async () => {
    const note = await service().create({ text: "Buy milk" })

    expect(note).toEqual({ id: "n1", text: "Buy milk", createdAt: "2026-01-02T03:04:05.000Z" })
  })

  it("lists the newest note first", async () => {
    const repository = new MemoryNotesRepository([
      { id: "old", text: "Old", createdAt: "2026-01-01T00:00:00.000Z" },
      { id: "new", text: "New", createdAt: "2026-01-03T00:00:00.000Z" },
    ])

    const notes = await service(repository).list()

    expect(notes.map((note) => note.id)).toEqual(["new", "old"])
  })

  it("reports a missing note as not found", async () => {
    await expect(service().remove("nope")).rejects.toMatchObject({ code: "not_found" })
  })
})
