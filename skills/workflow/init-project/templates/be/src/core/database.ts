import { type DrizzleD1Database, drizzle } from "drizzle-orm/d1"
import * as schema from "../db/schema"

export type Database = DrizzleD1Database<typeof schema>

export const database = (db: D1Database): Database => drizzle(db, { schema })
