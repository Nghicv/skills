"use server"

import { createNoteInputSchema } from "@__APP_SLUG__/shared"
import { updateTag } from "next/cache"
import type { AppError } from "@/shared/lib/app-error"
import { notesApi, notesTag } from "../api/notes-api"

export type CreateNoteState = { status: "idle" } | { status: "saved" } | { status: "failed"; error: AppError }

export async function createNote(_previous: CreateNoteState, form: FormData): Promise<CreateNoteState> {
  const input = createNoteInputSchema.safeParse({ text: form.get("text") })
  if (!input.success) {
    return {
      status: "failed",
      error: { kind: "invalid", issues: input.error.issues.map((issue) => issue.message) },
    }
  }
  const result = await notesApi.create(input.data)
  if (!result.ok) return { status: "failed", error: result.error }
  updateTag(notesTag)
  return { status: "saved" }
}
