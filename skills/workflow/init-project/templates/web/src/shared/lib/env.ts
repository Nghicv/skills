import { z } from "zod"

const envSchema = z.object({
  API_URL: z.url(),
  API_TOKEN: z.string().min(1),
})

export type Env = z.infer<typeof envSchema>

export const readEnv = (): Env =>
  envSchema.parse({ API_URL: process.env.API_URL, API_TOKEN: process.env.API_TOKEN })
