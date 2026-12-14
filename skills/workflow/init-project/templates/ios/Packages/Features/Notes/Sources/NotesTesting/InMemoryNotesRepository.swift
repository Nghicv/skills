import Core
import CoreTesting
import Foundation
import NotesInterface

public actor InMemoryNotesRepository: NotesRepository {
    private var notes: [Note]
    private var failure: AppError?
    private let ids = SequentialIdentifiers(prefix: "note")

    public init(notes: [Note] = [], failure: AppError? = nil) {
        self.notes = notes
        self.failure = failure
    }

    public func fail(with error: AppError?) {
        failure = error
    }

    public func list() throws(AppError) -> [Note] {
        try throwIfFailing()
        return notes.sorted { $0.createdAt > $1.createdAt }
    }

    public func add(text: NoteText) throws(AppError) -> Note {
        try throwIfFailing()
        let createdAt = Date(timeIntervalSince1970: Double(notes.count + 1))
        let note = Note(id: ids.next(), text: text.value, createdAt: createdAt)
        notes.append(note)
        return note
    }

    public func delete(id: Note.ID) throws(AppError) {
        try throwIfFailing()
        guard notes.contains(where: { $0.id == id }) else { throw .notFound }
        notes.removeAll { $0.id == id }
    }

    private func throwIfFailing() throws(AppError) {
        if let failure { throw failure }
    }
}
