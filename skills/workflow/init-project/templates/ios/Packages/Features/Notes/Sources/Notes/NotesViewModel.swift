import Core
import NotesInterface
import Observation

@MainActor
@Observable
public final class NotesViewModel: ViewModel {
    public struct State: Equatable {
        public var notes: Loadable<[Note]> = .idle
        public var draft = ""
        public var error: AppError?
    }

    public enum Action {
        case appeared
        case draftChanged(String)
        case addTapped
        case deleteTapped(Note.ID)
        case errorDismissed
    }

    public private(set) var state = State()
    private let repository: any NotesRepository

    public init(repository: any NotesRepository) {
        self.repository = repository
    }

    public func send(_ action: Action) async {
        switch action {
        case .appeared: await reload()
        case .draftChanged(let text): state.draft = text
        case .addTapped: await addDraft()
        case .deleteTapped(let id): await delete(id)
        case .errorDismissed: state.error = nil
        }
    }

    private func reload() async {
        if state.notes.value == nil {
            state.notes = .loading
        }
        do {
            state.notes = .loaded(try await repository.list())
        } catch {
            state.notes = .failed(error)
        }
    }

    private func addDraft() async {
        do {
            _ = try await repository.add(text: NoteText(state.draft))
            state.draft = ""
            await reload()
        } catch {
            state.error = error
        }
    }

    private func delete(_ id: Note.ID) async {
        do {
            try await repository.delete(id: id)
            await reload()
        } catch {
            state.error = error
        }
    }
}
