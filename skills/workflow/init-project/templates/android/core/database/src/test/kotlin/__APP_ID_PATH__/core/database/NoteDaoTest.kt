package __APP_ID__.core.database

import androidx.room.Room
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.test.runTest
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class NoteDaoTest {
    private val database = Room
        .inMemoryDatabaseBuilder(ApplicationProvider.getApplicationContext(), AppDatabase::class.java)
        .allowMainThreadQueries()
        .build()
    private val dao = database.noteDao()

    @After
    fun closeDatabase() {
        database.close()
    }

    @Test
    fun `notes are observed newest first`() = runTest {
        dao.upsertAll(listOf(entity("old", createdAtMillis = 1), entity("new", createdAtMillis = 2)))

        assertEquals(listOf("new", "old"), dao.observeAll().first().map { it.id })
    }

    @Test
    fun `deleting an unknown id deletes nothing`() = runTest {
        dao.upsert(entity("kept", createdAtMillis = 1))

        assertEquals(0, dao.deleteById("missing"))
        assertEquals(listOf("kept"), dao.observeAll().first().map { it.id })
    }

    private fun entity(id: String, createdAtMillis: Long) = NoteEntity(id, "text $id", createdAtMillis)
}
