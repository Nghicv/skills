import type { Services } from "./services"

export type Bindings = {
  DB: D1Database
  API_TOKEN: string
}

export type Variables = {
  requestId: string
  services: Services
}

export type AppEnv = { Bindings: Bindings; Variables: Variables }
