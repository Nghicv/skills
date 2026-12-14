import { zValidator } from "@hono/zod-validator"
import { createNoteInputSchema } from "@__APP_SLUG__/shared"
import { Hono } from "hono"
import type { AppEnv } from "../../env"

export const notesRoutes = new Hono<AppEnv>()
  .get("/", async (c) => c.json(await c.var.services.notes.list()))
  .post("/", zValidator("json", createNoteInputSchema), async (c) =>
    c.json(await c.var.services.notes.create(c.req.valid("json")), 201),
  )
  .delete("/:id", async (c) => {
    await c.var.services.notes.remove(c.req.param("id"))
    return c.body(null, 204)
  })
