import Core
import Testing

struct LoadableTests {
    @Test func loadedExposesItsValue() {
        let loadable = Loadable.loaded([1, 2])

        #expect(loadable.value == [1, 2])
        #expect(loadable.error == nil)
    }

    @Test func failedExposesItsError() {
        let loadable = Loadable<Int>.failed(.notFound)

        #expect(loadable.value == nil)
        #expect(loadable.error == .notFound)
    }
}
