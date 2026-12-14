import type { Context } from "hono"
import { bearerAuth } from "hono/bearer-auth"
import type { AppEnv } from "../env"

export const requireToken = () =>
  bearerAuth({ verifyToken: (token, c: Context<AppEnv>) => token === c.env.API_TOKEN })
