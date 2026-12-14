import { env } from "cloudflare:workers"
import { describe, expect, it } from "vitest"
import { createApp } from "../../app"

const headers = { "content-type": "application/json", authorization: `Bearer ${env.API_TOKEN}` }

const post = (body: unknown) =>
  createApp().request("/notes", { method: "POST", headers, body: JSON.stringify(body) }, env)

describe("POST /notes", () => {
  it("creates a note and returns 201", async () => {
    const response = await post({ text: "Buy milk" })

    expect(response.status).toBe(201)
    expect(await response.json()).toMatchObject({ text: "Buy milk" })
  })

  it("rejects blank text with 400", async () => {
    const response = await post({ text: "  " })

    expect(response.status).toBe(400)
  })

  it("rejects a request without the API token with 401", async () => {
    const response = await createApp().request("/notes", { method: "POST", body: "{}" }, env)

    expect(response.status).toBe(401)
  })
})

describe("GET /notes", () => {
  it("returns a stored note", async () => {
    await post({ text: "Call the plumber" })

    const response = await createApp().request("/notes", { headers }, env)

    expect(await response.json()).toContainEqual(expect.objectContaining({ text: "Call the plumber" }))
  })
})

describe("DELETE /notes/:id", () => {
  it("returns 404 for an unknown note", async () => {
    const response = await createApp().request("/notes/nope", { method: "DELETE", headers }, env)

    expect(response.status).toBe(404)
    expect(await response.json()).toEqual({ error: { code: "not_found", message: "Note not found" } })
  })
})
