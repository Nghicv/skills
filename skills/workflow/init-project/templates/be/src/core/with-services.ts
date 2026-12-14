import { createMiddleware } from "hono/factory"
import type { AppEnv, Bindings } from "../env"
import type { Services } from "../services"

export const withServices = (make: (env: Bindings) => Services) =>
  createMiddleware<AppEnv>(async (c, next) => {
    c.set("services", make(c.env))
    await next()
  })
