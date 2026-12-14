import Core
import Foundation
import NotesInterface

public actor FileNotesRepository: NotesRepository {
    private let fileURL: URL
    private let dates: any DateProvider
    private let ids: any IdentifierProvider

    public init(fileURL: URL, dates: any DateProvider, ids: any IdentifierProvider) {
        self.fileURL = fileURL
        self.dates = dates
        self.ids = ids
    }

    public func list() throws(AppError) -> [Note] {
        try load().sorted { $0.createdAt > $1.createdAt }
    }

    public func add(text: NoteText) throws(AppError) -> Note {
        let note = Note(id: ids.next(), text: text.value, createdAt: dates.now())
        try save(load() + [note])
        return note
    }

    public func delete(id: Note.ID) throws(AppError) {
        let notes = try load()
        guard notes.contains(where: { $0.id == id }) else { throw .notFound }
        try save(notes.filter { $0.id != id })
    }

    private func load() throws(AppError) -> [Note] {
        guard FileManager.default.fileExists(atPath: fileURL.path) else { return [] }
        do {
            return try JSONDecoder().decode([Note].self, from: Data(contentsOf: fileURL))
        } catch {
            throw .storage(error.localizedDescription)
        }
    }

    private func save(_ notes: [Note]) throws(AppError) {
        do {
            let folder = fileURL.deletingLastPathComponent()
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
            try JSONEncoder().encode(notes).write(to: fileURL, options: .atomic)
        } catch {
            throw .storage(error.localizedDescription)
        }
    }
}
