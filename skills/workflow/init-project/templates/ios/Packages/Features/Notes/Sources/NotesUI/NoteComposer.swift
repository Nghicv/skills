import DesignSystem
import SwiftUI

struct NoteComposer: View {
    @Binding var draft: String
    let onAdd: () -> Void

    var body: some View {
        HStack(spacing: Theme.Spacing.small) {
            TextField("New note", text: $draft)
                .textFieldStyle(.roundedBorder)
                .accessibilityIdentifier("notes.draft")
                .onSubmit(onAdd)
            Button("Add", action: onAdd)
                .accessibilityIdentifier("notes.add")
        }
        .padding(Theme.Spacing.medium)
        .background(.bar)
    }
}
