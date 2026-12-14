import Core
import Synchronization

public final class SequentialIdentifiers: IdentifierProvider {
    private let prefix: String
    private let counter = Mutex(0)

    public init(prefix: String = "id") {
        self.prefix = prefix
    }

    public func next() -> String {
        let value = counter.withLock { count in
            count += 1
            return count
        }
        return "\(prefix)-\(value)"
    }
}
