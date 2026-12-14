import DesignSystem
import NotesInterface
import SwiftUI

struct NoteRow: View {
    let note: Note
    let onDelete: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: Theme.Spacing.small) {
            Text(note.text)
            Text(note.createdAt, style: .date)
                .font(.caption)
                .foregroundStyle(Theme.Palette.secondaryText)
        }
        .swipeActions {
            Button("Delete", role: .destructive, action: onDelete)
        }
    }
}
