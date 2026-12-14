package __APP_ID__.feature.notes.impl

import __APP_ID__.core.common.AppError
import __APP_ID__.core.model.Note
import __APP_ID__.core.ui.LoadState
import __APP_ID__.core.ui.UiAction
import __APP_ID__.core.ui.UiEffect
import __APP_ID__.core.ui.UiState

data class NotesState(val notes: LoadState<List<Note>> = LoadState.Loading, val draft: String = "") : UiState {
    val canAdd: Boolean
        get() = draft.isNotBlank()
}

sealed interface NotesAction : UiAction {
    data class DraftChanged(val text: String) : NotesAction

    data object AddClicked : NotesAction

    data class DeleteClicked(val id: String) : NotesAction

    data object RetryClicked : NotesAction
}

sealed interface NotesEffect : UiEffect {
    data class ShowError(val error: AppError) : NotesEffect
}
