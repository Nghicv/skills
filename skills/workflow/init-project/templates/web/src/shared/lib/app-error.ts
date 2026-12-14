export type AppError =
  | { kind: "network" }
  | { kind: "not_found" }
  | { kind: "invalid"; issues: string[] }
  | { kind: "unexpected"; message: string }
