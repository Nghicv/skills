"use client"

import { Button } from "@/shared/ui/button"
import { ErrorState } from "@/shared/ui/error-state"

export default function NotesError({ error, reset }: { error: Error; reset: () => void }) {
  return (
    <main>
      <ErrorState message={error.message} />
      <Button onClick={reset}>Try again</Button>
    </main>
  )
}
