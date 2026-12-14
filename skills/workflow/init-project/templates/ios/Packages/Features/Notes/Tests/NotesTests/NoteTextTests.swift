import Core
import NotesInterface
import Testing

struct NoteTextTests {
    @Test func trimsWhitespace() throws {
        #expect(try NoteText("  Buy milk \n").value == "Buy milk")
    }

    @Test func rejectsTextLongerThanTheLimit() {
        let tooLong = String(repeating: "a", count: NoteText.maxLength + 1)

        #expect(throws: AppError.invalidInput("too long")) {
            try NoteText(tooLong)
        }
    }
}
