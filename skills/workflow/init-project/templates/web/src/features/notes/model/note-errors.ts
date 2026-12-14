import type { AppError } from "@/shared/lib/app-error"

export function describeNoteError(error: AppError): string {
  switch (error.kind) {
    case "network":
      return "Could not reach the server. Check your connection and try again."
    case "not_found":
      return "This note no longer exists."
    case "invalid":
      return error.issues.join(" ") || "The note is not valid."
    case "unexpected":
      return `Something went wrong (${error.message}).`
  }
}
