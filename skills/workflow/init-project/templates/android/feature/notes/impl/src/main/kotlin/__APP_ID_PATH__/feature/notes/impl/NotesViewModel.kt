package __APP_ID__.feature.notes.impl

import __APP_ID__.core.common.AppError
import __APP_ID__.core.common.AppResult
import __APP_ID__.core.data.NotesRepository
import __APP_ID__.core.ui.LoadState
import __APP_ID__.core.ui.StateViewModel
import androidx.lifecycle.viewModelScope
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.launchIn
import kotlinx.coroutines.flow.onEach
import kotlinx.coroutines.launch
import javax.inject.Inject

@HiltViewModel
class NotesViewModel @Inject constructor(private val repository: NotesRepository) :
    StateViewModel<NotesState, NotesAction, NotesEffect>(NotesState()) {
    init {
        observeNotes()
    }

    override fun onAction(action: NotesAction) = when (action) {
        is NotesAction.DraftChanged -> updateState { copy(draft = action.text) }
        NotesAction.AddClicked -> addDraft()
        is NotesAction.DeleteClicked -> delete(action.id)
        NotesAction.RetryClicked -> retry()
    }

    private fun observeNotes() {
        repository.observeNotes()
            .onEach { notes -> updateState { copy(notes = LoadState.Loaded(notes)) } }
            .catch { updateState { copy(notes = LoadState.Failed(AppError.Unexpected(it))) } }
            .launchIn(viewModelScope)
    }

    private fun addDraft() {
        val text = currentState.draft.trim()
        if (text.isEmpty()) return
        viewModelScope.launch {
            when (val result = repository.add(text)) {
                is AppResult.Ok -> updateState { copy(draft = "") }
                is AppResult.Err -> sendEffect(NotesEffect.ShowError(result.error))
            }
        }
    }

    private fun delete(id: String) = launchReporting { repository.delete(id) }

    private fun retry() {
        if (currentState.notes is LoadState.Failed) {
            updateState { copy(notes = LoadState.Loading) }
            observeNotes()
        }
        launchReporting { repository.sync() }
    }

    private fun launchReporting(call: suspend () -> AppResult<*>) {
        viewModelScope.launch {
            val result = call()
            if (result is AppResult.Err) sendEffect(NotesEffect.ShowError(result.error))
        }
    }
}
