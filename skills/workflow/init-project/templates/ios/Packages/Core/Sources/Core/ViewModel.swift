import Observation

@MainActor
public protocol ViewModel: AnyObject, Observable {
    associatedtype State
    associatedtype Action

    var state: State { get }

    func send(_ action: Action) async
}
