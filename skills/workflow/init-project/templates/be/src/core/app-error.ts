import type { ContentfulStatusCode } from "hono/utils/http-status"

export type AppErrorCode = "not_found" | "invalid" | "conflict" | "unauthorized"

export class AppError extends Error {
  constructor(
    readonly code: AppErrorCode,
    message: string,
    readonly status: ContentfulStatusCode,
  ) {
    super(message)
  }

  static notFound(what: string): AppError {
    return new AppError("not_found", `${what} not found`, 404)
  }
}
