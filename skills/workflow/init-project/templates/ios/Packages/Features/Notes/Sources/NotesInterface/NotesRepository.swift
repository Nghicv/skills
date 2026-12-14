import Core

public protocol NotesRepository: Sendable {
    func list() async throws(AppError) -> [Note]
    func add(text: NoteText) async throws(AppError) -> Note
    func delete(id: Note.ID) async throws(AppError)
}
