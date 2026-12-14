import { describe, expect, it, vi } from "vitest"
import { notesApi } from "./notes-api"

const note = { id: "n1", text: "Buy milk", createdAt: "2026-01-02T03:04:05.000Z" }

describe("notesApi.list", () => {
  it("returns the notes sent by the API", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(Response.json([note]))

    const result = await notesApi.list()

    expect(result).toEqual({ ok: true, value: [note] })
  })

  it("returns a network error when the API is unreachable", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("fetch failed"))

    const result = await notesApi.list()

    expect(result).toEqual({ ok: false, error: { kind: "network" } })
  })

  it("rejects a payload that does not match the schema", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(Response.json([{ id: 1 }]))

    const result = await notesApi.list()

    expect(result.ok).toBe(false)
  })

  it("sends the API token", async () => {
    const fetch = vi.spyOn(globalThis, "fetch").mockResolvedValue(Response.json([]))

    await notesApi.list()

    const headers = new Headers(fetch.mock.calls[0]?.[1]?.headers)
    expect(headers.get("authorization")).toBe("Bearer test-token")
  })
})

describe("notesApi.remove", () => {
  it("accepts an empty 204 response", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(null, { status: 204 }))

    const result = await notesApi.remove("n1")

    expect(result).toEqual({ ok: true, value: undefined })
  })

  it("reports a missing note as not found", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(null, { status: 404 }))

    const result = await notesApi.remove("n1")

    expect(result).toEqual({ ok: false, error: { kind: "not_found" } })
  })
})
