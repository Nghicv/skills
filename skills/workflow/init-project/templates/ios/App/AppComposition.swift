import Core
import Foundation
import Notes
import NotesInterface
import NotesUI
import SwiftUI

@MainActor
final class AppComposition {
    private let notesRepository: any NotesRepository

    init(notesRepository: any NotesRepository) {
        self.notesRepository = notesRepository
    }

    static func live() -> AppComposition {
        AppComposition(
            notesRepository: FileNotesRepository(
                fileURL: URL.applicationSupportDirectory.appending(path: "notes.json"),
                dates: SystemDateProvider(),
                ids: UUIDIdentifierProvider()
            )
        )
    }

    @ViewBuilder
    func view(for route: NotesRoute) -> some View {
        switch route {
        case .list:
            NotesView(viewModel: NotesViewModel(repository: notesRepository))
                .navigationTitle("Notes")
        }
    }
}
