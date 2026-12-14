public enum AppError: Error, Equatable, Sendable {
    case network
    case notFound
    case invalidInput(String)
    case storage(String)
    case unexpected(String)
}
