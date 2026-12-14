import Core
import Foundation

public struct NoteText: Equatable, Sendable {
    public static let maxLength = 500

    public let value: String

    public init(_ raw: String) throws(AppError) {
        let trimmed = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { throw .invalidInput("empty") }
        guard trimmed.count <= Self.maxLength else { throw .invalidInput("too long") }
        value = trimmed
    }
}
