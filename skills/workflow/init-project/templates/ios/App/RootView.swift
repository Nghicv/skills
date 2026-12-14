import NotesInterface
import SwiftUI

struct RootView: View {
    let composition: AppComposition
    @State private var path: [NotesRoute] = []

    var body: some View {
        NavigationStack(path: $path) {
            composition.view(for: .list)
                .navigationDestination(for: NotesRoute.self) { route in
                    composition.view(for: route)
                }
        }
    }
}
