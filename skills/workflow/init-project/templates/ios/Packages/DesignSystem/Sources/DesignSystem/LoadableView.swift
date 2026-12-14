import Core
import SwiftUI

public struct LoadableView<Value: Sendable, Content: View>: View {
    private let loadable: Loadable<Value>
    private let retry: () async -> Void
    private let content: (Value) -> Content

    public init(
        _ loadable: Loadable<Value>,
        @ViewBuilder content: @escaping (Value) -> Content,
        retry: @escaping () async -> Void
    ) {
        self.loadable = loadable
        self.retry = retry
        self.content = content
    }

    public var body: some View {
        switch loadable {
        case .idle, .loading:
            ProgressView()
                .frame(maxWidth: .infinity, maxHeight: .infinity)
        case .loaded(let value):
            content(value)
        case .failed(let error):
            ErrorStateView(error: error, retry: retry)
        }
    }
}
