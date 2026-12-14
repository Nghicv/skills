import Core
import CoreTesting
import Foundation
import Notes
import NotesInterface
import Testing

struct FileNotesRepositoryTests {
    let fileURL = FileManager.default.temporaryDirectory
        .appending(path: UUID().uuidString)
        .appending(path: "notes.json")

    func makeRepository() -> FileNotesRepository {
        FileNotesRepository(fileURL: fileURL, dates: FixedDateProvider(), ids: SequentialIdentifiers(prefix: "note"))
    }

    @Test func listIsEmptyWhenTheFileDoesNotExist() async throws {
        let notes = try await makeRepository().list()

        #expect(notes.isEmpty)
    }

    @Test func addedNotesSurviveANewInstance() async throws {
        let added = try await makeRepository().add(text: NoteText("Buy milk"))

        let notes = try await makeRepository().list()

        #expect(notes == [added])
    }

    @Test func deletingAMissingNoteThrowsNotFound() async {
        await #expect(throws: AppError.notFound) {
            try await makeRepository().delete(id: "missing")
        }
    }

    @Test func aCorruptFileThrowsAStorageError() async throws {
        try FileManager.default.createDirectory(at: fileURL.deletingLastPathComponent(), withIntermediateDirectories: true)
        try Data("not json".utf8).write(to: fileURL)

        await #expect {
            try await makeRepository().list()
        } throws: { error in
            if case .storage = error as? AppError { true } else { false }
        }
    }
}
