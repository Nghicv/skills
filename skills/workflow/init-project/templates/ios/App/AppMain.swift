import SwiftUI

@main
struct AppMain: App {
    @State private var composition = AppComposition.live()

    var body: some Scene {
        WindowGroup {
            RootView(composition: composition)
        }
    }
}
