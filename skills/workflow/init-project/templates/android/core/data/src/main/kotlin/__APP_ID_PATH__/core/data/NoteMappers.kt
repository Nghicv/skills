package __APP_ID__.core.data

import __APP_ID__.core.database.NoteEntity
import __APP_ID__.core.model.Note
import __APP_ID__.core.network.NetworkNote

internal fun NoteEntity.asExternalModel() = Note(id = id, text = text, createdAtMillis = createdAtMillis)

internal fun Note.asEntity() = NoteEntity(id = id, text = text, createdAtMillis = createdAtMillis)

internal fun NetworkNote.asEntity() = NoteEntity(id = id, text = text, createdAtMillis = createdAtMillis)
