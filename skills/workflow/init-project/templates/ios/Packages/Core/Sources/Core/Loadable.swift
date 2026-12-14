public enum Loadable<Value: Sendable>: Sendable {
    case idle
    case loading
    case loaded(Value)
    case failed(AppError)
}

extension Loadable: Equatable where Value: Equatable {}

extension Loadable {
    public var value: Value? {
        if case .loaded(let value) = self { value } else { nil }
    }

    public var error: AppError? {
        if case .failed(let error) = self { error } else { nil }
    }
}
