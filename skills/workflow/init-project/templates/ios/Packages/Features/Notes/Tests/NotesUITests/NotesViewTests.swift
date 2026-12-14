import Notes
import NotesTesting
import NotesUI
import SwiftUI
import Testing

@MainActor
struct NotesViewTests {
    @Test func rendersWithAViewModel() {
        let view = NotesView(viewModel: NotesViewModel(repository: InMemoryNotesRepository()))

        #expect(ImageRenderer(content: view).cgImage != nil)
    }
}
