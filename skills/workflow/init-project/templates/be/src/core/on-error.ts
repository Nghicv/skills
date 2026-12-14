import type { ErrorHandler } from "hono"
import { HTTPException } from "hono/http-exception"
import type { AppEnv } from "../env"
import { AppError } from "./app-error"

export const onError: ErrorHandler<AppEnv> = (error, c) => {
  if (error instanceof AppError) {
    return c.json({ error: { code: error.code, message: error.message } }, error.status)
  }
  if (error instanceof HTTPException) {
    return error.getResponse()
  }
  console.error(JSON.stringify({ requestId: c.var.requestId, error: String(error) }))
  return c.json({ error: { code: "internal", message: "Internal error" } }, 500)
}
