package __APP_ID__.core.data

import __APP_ID__.core.common.AppResult
import __APP_ID__.core.model.Note
import kotlinx.coroutines.flow.Flow

interface NotesRepository {
    fun observeNotes(): Flow<List<Note>>

    suspend fun add(text: String): AppResult<Note>

    suspend fun delete(id: String): AppResult<Unit>

    suspend fun sync(): AppResult<Unit>
}
