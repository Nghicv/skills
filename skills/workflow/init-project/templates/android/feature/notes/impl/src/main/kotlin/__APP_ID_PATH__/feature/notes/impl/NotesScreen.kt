package __APP_ID__.feature.notes.impl

import __APP_ID__.core.designsystem.AppTheme
import __APP_ID__.core.designsystem.Spacing
import __APP_ID__.core.designsystem.component.LoadingState
import __APP_ID__.core.designsystem.component.MessageState
import __APP_ID__.core.model.Note
import __APP_ID__.core.ui.LoadState
import __APP_ID__.core.ui.messageRes
import __APP_ID__.feature.notes.impl.component.NoteRow
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Button
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.tooling.preview.Preview

@OptIn(ExperimentalMaterial3Api::class)
@Composable
internal fun NotesScreen(
    state: NotesState,
    snackbar: SnackbarHostState,
    onAction: (NotesAction) -> Unit,
    modifier: Modifier = Modifier,
) {
    Scaffold(
        modifier = modifier,
        topBar = { TopAppBar(title = { Text(stringResource(R.string.notes_title)) }) },
        snackbarHost = { SnackbarHost(snackbar) },
    ) { padding ->
        Column(modifier = Modifier.fillMaxSize().padding(padding)) {
            DraftInput(draft = state.draft, canAdd = state.canAdd, onAction = onAction)
            NotesContent(notes = state.notes, onAction = onAction)
        }
    }
}

@Composable
private fun DraftInput(draft: String, canAdd: Boolean, onAction: (NotesAction) -> Unit) {
    Row(
        modifier = Modifier.padding(horizontal = Spacing.medium, vertical = Spacing.small),
        horizontalArrangement = Arrangement.spacedBy(Spacing.small),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        OutlinedTextField(
            value = draft,
            onValueChange = { onAction(NotesAction.DraftChanged(it)) },
            label = { Text(stringResource(R.string.notes_draft_label)) },
            singleLine = true,
            modifier = Modifier.weight(1f),
        )
        Button(onClick = { onAction(NotesAction.AddClicked) }, enabled = canAdd) {
            Text(stringResource(R.string.notes_add))
        }
    }
}

@Composable
private fun NotesContent(notes: LoadState<List<Note>>, onAction: (NotesAction) -> Unit) {
    when (notes) {
        LoadState.Loading -> LoadingState()

        is LoadState.Failed -> MessageState(
            message = stringResource(notes.error.messageRes()),
            actionLabel = stringResource(R.string.notes_retry),
            onAction = { onAction(NotesAction.RetryClicked) },
        )

        is LoadState.Loaded -> if (notes.value.isEmpty()) {
            MessageState(message = stringResource(R.string.notes_empty))
        } else {
            LazyColumn(modifier = Modifier.fillMaxSize()) {
                items(notes.value, key = Note::id) { note ->
                    NoteRow(note = note, onDelete = { onAction(NotesAction.DeleteClicked(note.id)) })
                }
            }
        }
    }
}

@Preview
@Composable
private fun NotesScreenPreview() {
    AppTheme {
        NotesScreen(
            state = NotesState(
                notes = LoadState.Loaded(
                    listOf(
                        Note(id = "1", text = "Buy milk", createdAtMillis = 0),
                        Note(id = "2", text = "Call the bank", createdAtMillis = 0),
                    ),
                ),
                draft = "Water the plants",
            ),
            snackbar = remember { SnackbarHostState() },
            onAction = {},
        )
    }
}
