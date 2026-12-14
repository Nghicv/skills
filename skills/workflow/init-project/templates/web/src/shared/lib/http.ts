import type { z } from "zod"
import { readEnv } from "./env"
import { err, ok, type Result } from "./result"

export type RequestOptions = RequestInit & { next?: { tags?: string[] } }

const send = async (path: string, init: RequestOptions): Promise<Response | undefined> => {
  const env = readEnv()
  try {
    return await fetch(new URL(path, env.API_URL), {
      ...init,
      headers: {
        "content-type": "application/json",
        authorization: `Bearer ${env.API_TOKEN}`,
        ...init.headers,
      },
    })
  } catch {
    return undefined
  }
}

export async function request<T>(
  path: string,
  schema: z.ZodType<T>,
  init: RequestOptions = {},
): Promise<Result<T>> {
  const response = await send(path, init)
  if (!response) return err({ kind: "network" })
  if (response.status === 404) return err({ kind: "not_found" })
  if (!response.ok) return err({ kind: "unexpected", message: `HTTP ${response.status}` })
  const parsed = schema.safeParse(response.status === 204 ? undefined : await response.json())
  return parsed.success
    ? ok(parsed.data)
    : err({ kind: "invalid", issues: parsed.error.issues.map((issue) => issue.message) })
}
