import { Hono } from "hono"
import { requestId } from "hono/request-id"
import { requireToken } from "./core/auth"
import { onError } from "./core/on-error"
import { withServices } from "./core/with-services"
import type { AppEnv } from "./env"
import { notesRoutes } from "./modules/notes/routes"
import { liveServices } from "./services"

export function createApp(makeServices = liveServices) {
  return new Hono<AppEnv>()
    .use(requestId())
    .get("/health", (c) => c.json({ status: "ok" }))
    .use(requireToken())
    .use(withServices(makeServices))
    .route("/notes", notesRoutes)
    .onError(onError)
}

export type AppType = ReturnType<typeof createApp>
