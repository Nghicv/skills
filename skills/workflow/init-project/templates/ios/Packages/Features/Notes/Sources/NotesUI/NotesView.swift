import DesignSystem
import Notes
import NotesInterface
import SwiftUI

public struct NotesView: View {
    @State private var viewModel: NotesViewModel

    public init(viewModel: NotesViewModel) {
        _viewModel = State(initialValue: viewModel)
    }

    public var body: some View {
        LoadableView(viewModel.state.notes) { notes in
            List(notes) { note in
                NoteRow(note: note) {
                    Task { await viewModel.send(.deleteTapped(note.id)) }
                }
            }
            .overlay {
                if notes.isEmpty {
                    ContentUnavailableView("No notes yet", systemImage: "note.text")
                }
            }
        } retry: {
            await viewModel.send(.appeared)
        }
        .safeAreaInset(edge: .bottom) {
            NoteComposer(draft: draftBinding) {
                Task { await viewModel.send(.addTapped) }
            }
        }
        .alert(
            "Could not save",
            isPresented: errorIsPresented,
            presenting: viewModel.state.error
        ) { _ in
            Button("OK") { Task { await viewModel.send(.errorDismissed) } }
        } message: { error in
            Text(error.userMessage)
        }
        .task { await viewModel.send(.appeared) }
    }

    private var draftBinding: Binding<String> {
        Binding(
            get: { viewModel.state.draft },
            set: { text in Task { await viewModel.send(.draftChanged(text)) } }
        )
    }

    private var errorIsPresented: Binding<Bool> {
        Binding(
            get: { viewModel.state.error != nil },
            set: { isPresented in
                if !isPresented { Task { await viewModel.send(.errorDismissed) } }
            }
        )
    }
}
