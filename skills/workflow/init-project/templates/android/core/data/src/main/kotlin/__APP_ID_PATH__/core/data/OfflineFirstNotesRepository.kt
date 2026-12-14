package __APP_ID__.core.data

import __APP_ID__.core.common.AppDispatchers
import __APP_ID__.core.common.AppError
import __APP_ID__.core.common.AppResult
import __APP_ID__.core.common.Clock
import __APP_ID__.core.common.Dispatcher
import __APP_ID__.core.common.IdGenerator
import __APP_ID__.core.common.appResultOf
import __APP_ID__.core.database.NoteDao
import __APP_ID__.core.database.NoteEntity
import __APP_ID__.core.model.Note
import __APP_ID__.core.network.NetworkNote
import __APP_ID__.core.network.NotesNetworkDataSource
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.withContext
import javax.inject.Inject

internal class OfflineFirstNotesRepository @Inject constructor(
    private val dao: NoteDao,
    private val network: NotesNetworkDataSource,
    private val clock: Clock,
    private val ids: IdGenerator,
    @Dispatcher(AppDispatchers.IO) private val io: CoroutineDispatcher,
) : NotesRepository {
    override fun observeNotes(): Flow<List<Note>> =
        dao.observeAll().map { rows -> rows.map(NoteEntity::asExternalModel) }

    override suspend fun add(text: String): AppResult<Note> = withContext(io) {
        appResultOf {
            val note = Note(id = ids.next(), text = text, createdAtMillis = clock.nowMillis())
            dao.upsert(note.asEntity())
            note
        }
    }

    override suspend fun delete(id: String): AppResult<Unit> = withContext(io) {
        when (val deleted = appResultOf { dao.deleteById(id) }) {
            is AppResult.Ok -> if (deleted.value == 0) AppResult.Err(AppError.NotFound) else AppResult.Ok(Unit)
            is AppResult.Err -> deleted
        }
    }

    override suspend fun sync(): AppResult<Unit> = withContext(io) {
        appResultOf { dao.upsertAll(network.fetchNotes().map(NetworkNote::asEntity)) }
    }
}
