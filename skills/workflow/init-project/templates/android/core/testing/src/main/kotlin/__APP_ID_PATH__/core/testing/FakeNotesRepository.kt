package __APP_ID__.core.testing

import __APP_ID__.core.common.AppError
import __APP_ID__.core.common.AppResult
import __APP_ID__.core.data.NotesRepository
import __APP_ID__.core.model.Note
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.update

class FakeNotesRepository(private val clock: TestClock = TestClock()) : NotesRepository {
    val notes = MutableStateFlow(emptyList<Note>())
    private var nextId = 1
    private var nextError: AppError? = null

    fun failNextWith(error: AppError) {
        nextError = error
    }

    override fun observeNotes(): Flow<List<Note>> = notes

    override suspend fun add(text: String): AppResult<Note> = respond {
        Note(id = "n${nextId++}", text = text, createdAtMillis = clock.nowMillis()).also { note ->
            notes.update { listOf(note) + it }
        }
    }

    override suspend fun delete(id: String): AppResult<Unit> = respond {
        notes.update { current -> current.filterNot { it.id == id } }
    }

    override suspend fun sync(): AppResult<Unit> = respond {}

    private fun <T> respond(success: () -> T): AppResult<T> {
        val error = nextError ?: return AppResult.Ok(success())
        nextError = null
        return AppResult.Err(error)
    }
}
