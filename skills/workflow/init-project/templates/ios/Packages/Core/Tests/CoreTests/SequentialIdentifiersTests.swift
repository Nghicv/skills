import CoreTesting
import Testing

struct SequentialIdentifiersTests {
    @Test func countsUpFromOne() {
        let ids = SequentialIdentifiers(prefix: "note")

        #expect([ids.next(), ids.next()] == ["note-1", "note-2"])
    }
}
