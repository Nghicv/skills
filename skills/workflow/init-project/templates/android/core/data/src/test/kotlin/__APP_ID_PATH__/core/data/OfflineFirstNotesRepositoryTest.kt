package __APP_ID__.core.data

import __APP_ID__.core.common.AppError
import __APP_ID__.core.common.AppResult
import __APP_ID__.core.database.NoteDao
import __APP_ID__.core.database.NoteEntity
import __APP_ID__.core.model.Note
import __APP_ID__.core.network.NetworkNote
import __APP_ID__.core.network.NotesNetworkDataSource
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Test
import java.io.IOException

class OfflineFirstNotesRepositoryTest {
    private val dispatcher = StandardTestDispatcher()
    private val dao = InMemoryNoteDao()
    private val network = StubNotesNetwork()
    private val repository = OfflineFirstNotesRepository(
        dao = dao,
        network = network,
        clock = { 1_000L },
        ids = { "n1" },
        io = dispatcher,
    )

    @Test
    fun `adding stores the note with a new id and the current time`() = runTest(dispatcher) {
        val result = repository.add("Buy milk")

        val expected = Note(id = "n1", text = "Buy milk", createdAtMillis = 1_000L)
        assertEquals(AppResult.Ok(expected), result)
        assertEquals(listOf(expected), repository.observeNotes().first())
    }

    @Test
    fun `deleting an unknown note is not found`() = runTest(dispatcher) {
        assertEquals(AppResult.Err(AppError.NotFound), repository.delete("missing"))
    }

    @Test
    fun `sync stores remote notes`() = runTest(dispatcher) {
        network.notes = listOf(NetworkNote(id = "r1", text = "Remote", createdAtMillis = 5L))

        assertEquals(AppResult.Ok(Unit), repository.sync())
        assertEquals(listOf("r1"), repository.observeNotes().first().map(Note::id))
    }

    @Test
    fun `sync without network is a network error`() = runTest(dispatcher) {
        network.failure = IOException("offline")

        assertEquals(AppResult.Err(AppError.Network), repository.sync())
    }
}

private class InMemoryNoteDao : NoteDao {
    private val rows = MutableStateFlow(emptyList<NoteEntity>())

    override fun observeAll(): Flow<List<NoteEntity>> = rows

    override suspend fun upsert(note: NoteEntity) = upsertAll(listOf(note))

    override suspend fun upsertAll(notes: List<NoteEntity>) {
        val ids = notes.map(NoteEntity::id).toSet()
        rows.value = (rows.value.filterNot { it.id in ids } + notes).sortedByDescending(NoteEntity::createdAtMillis)
    }

    override suspend fun deleteById(id: String): Int {
        val before = rows.value.size
        rows.value = rows.value.filterNot { it.id == id }
        return before - rows.value.size
    }
}

private class StubNotesNetwork : NotesNetworkDataSource {
    var notes: List<NetworkNote> = emptyList()
    var failure: Exception? = null

    override suspend fun fetchNotes(): List<NetworkNote> = failure?.let { throw it } ?: notes
}
