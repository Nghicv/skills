import { describe, expect, it } from "vitest"
import { describeNoteError } from "./note-errors"

describe("describeNoteError", () => {
  it("lists validation issues", () => {
    expect(describeNoteError({ kind: "invalid", issues: ["Too long."] })).toBe("Too long.")
  })

  it("names the HTTP failure", () => {
    expect(describeNoteError({ kind: "unexpected", message: "HTTP 500" })).toContain("HTTP 500")
  })
})
