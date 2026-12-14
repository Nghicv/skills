import Foundation

public protocol IdentifierProvider: Sendable {
    func next() -> String
}

public struct UUIDIdentifierProvider: IdentifierProvider {
    public init() {}

    public func next() -> String {
        UUID().uuidString
    }
}
