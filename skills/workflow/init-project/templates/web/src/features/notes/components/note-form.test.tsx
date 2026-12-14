import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { describe, expect, it, vi } from "vitest"
import { createNote } from "../actions/create-note"
import { NoteForm } from "./note-form"

vi.mock("../actions/create-note", () => ({ createNote: vi.fn() }))

describe("NoteForm", () => {
  it("sends the typed text to the create action", async () => {
    vi.mocked(createNote).mockResolvedValue({ status: "saved" })
    render(<NoteForm />)

    await userEvent.type(screen.getByLabelText("New note"), "Buy milk")
    await userEvent.click(screen.getByRole("button", { name: "Add" }))

    const form = vi.mocked(createNote).mock.calls[0]?.[1]
    expect(form?.get("text")).toBe("Buy milk")
    expect(screen.queryByRole("alert")).not.toBeInTheDocument()
  })

  it("shows why saving failed", async () => {
    vi.mocked(createNote).mockResolvedValue({ status: "failed", error: { kind: "network" } })
    render(<NoteForm />)

    await userEvent.type(screen.getByLabelText("New note"), "Buy milk")
    await userEvent.click(screen.getByRole("button", { name: "Add" }))

    expect(await screen.findByRole("alert")).toHaveTextContent("Could not reach the server")
  })
})
