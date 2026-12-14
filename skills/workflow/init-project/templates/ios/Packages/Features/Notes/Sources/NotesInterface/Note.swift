import Foundation

public struct Note: Identifiable, Equatable, Codable, Sendable {
    public let id: String
    public let text: String
    public let createdAt: Date

    public init(id: String, text: String, createdAt: Date) {
        self.id = id
        self.text = text
        self.createdAt = createdAt
    }
}
