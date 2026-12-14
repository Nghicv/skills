import Core
import Foundation

public struct FixedDateProvider: DateProvider {
    private let date: Date

    public init(_ date: Date = Date(timeIntervalSince1970: 0)) {
        self.date = date
    }

    public func now() -> Date {
        date
    }
}
