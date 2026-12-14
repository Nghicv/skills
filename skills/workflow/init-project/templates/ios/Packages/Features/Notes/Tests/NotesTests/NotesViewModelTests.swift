import Core
import Notes
import NotesInterface
import NotesTesting
import Testing

@MainActor
struct NotesViewModelTests {
    let repository = InMemoryNotesRepository()

    @Test func appearingLoadsTheNotes() async throws {
        _ = try await repository.add(text: NoteText("Buy milk"))
        let viewModel = NotesViewModel(repository: repository)

        await viewModel.send(.appeared)

        #expect(viewModel.state.notes.value?.map(\.text) == ["Buy milk"])
    }

    @Test func addingANoteClearsTheDraftAndShowsIt() async {
        let viewModel = NotesViewModel(repository: repository)

        await viewModel.send(.draftChanged("  Buy milk "))
        await viewModel.send(.addTapped)

        #expect(viewModel.state.draft.isEmpty)
        #expect(viewModel.state.notes.value?.map(\.text) == ["Buy milk"])
    }

    @Test func addingABlankNoteShowsAnInputError() async {
        let viewModel = NotesViewModel(repository: repository)

        await viewModel.send(.addTapped)

        #expect(viewModel.state.error == .invalidInput("empty"))
    }

    @Test func deletingANoteRemovesIt() async throws {
        let note = try await repository.add(text: NoteText("Buy milk"))
        let viewModel = NotesViewModel(repository: repository)

        await viewModel.send(.deleteTapped(note.id))

        #expect(viewModel.state.notes.value == [])
    }

    @Test func deletingAMissingNoteShowsNotFound() async {
        let viewModel = NotesViewModel(repository: repository)

        await viewModel.send(.deleteTapped("missing"))

        #expect(viewModel.state.error == .notFound)
    }

    @Test func aFailedLoadShowsTheError() async {
        await repository.fail(with: .storage("disk full"))
        let viewModel = NotesViewModel(repository: repository)

        await viewModel.send(.appeared)

        #expect(viewModel.state.notes == .failed(.storage("disk full")))
    }

    @Test func dismissingTheErrorClearsIt() async {
        let viewModel = NotesViewModel(repository: repository)
        await viewModel.send(.addTapped)

        await viewModel.send(.errorDismissed)

        #expect(viewModel.state.error == nil)
    }
}
