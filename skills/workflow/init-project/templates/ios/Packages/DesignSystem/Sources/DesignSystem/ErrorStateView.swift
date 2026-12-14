import Core
import SwiftUI

public struct ErrorStateView: View {
    private let error: AppError
    private let retry: () async -> Void

    public init(error: AppError, retry: @escaping () async -> Void) {
        self.error = error
        self.retry = retry
    }

    public var body: some View {
        ContentUnavailableView {
            Label("Something went wrong", systemImage: "exclamationmark.triangle")
        } description: {
            Text(error.userMessage)
        } actions: {
            Button("Retry") {
                Task { await retry() }
            }
        }
    }
}

extension AppError {
    public var userMessage: String {
        switch self {
        case .network: "Check your connection and try again."
        case .notFound: "This item no longer exists."
        case .invalidInput(let reason): "Invalid input: \(reason)."
        case .storage: "Could not read or save data on this device."
        case .unexpected: "An unexpected error occurred."
        }
    }
}
