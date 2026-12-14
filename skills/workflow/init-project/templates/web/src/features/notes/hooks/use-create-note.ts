"use client"

import { useActionState } from "react"
import { type CreateNoteState, createNote } from "../actions/create-note"
import { describeNoteError } from "../model/note-errors"

const idle: CreateNoteState = { status: "idle" }

export function useCreateNote() {
  const [state, submit, pending] = useActionState(createNote, idle)
  const error = state.status === "failed" ? describeNoteError(state.error) : undefined
  return { submit, pending, error }
}
