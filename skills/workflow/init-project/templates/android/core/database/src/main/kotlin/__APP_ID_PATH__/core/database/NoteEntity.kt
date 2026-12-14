package __APP_ID__.core.database

import androidx.room.ColumnInfo
import androidx.room.Entity
import androidx.room.PrimaryKey

@Entity(tableName = "notes")
data class NoteEntity(
    @PrimaryKey val id: String,
    val text: String,
    @ColumnInfo(name = "created_at_millis") val createdAtMillis: Long,
)
