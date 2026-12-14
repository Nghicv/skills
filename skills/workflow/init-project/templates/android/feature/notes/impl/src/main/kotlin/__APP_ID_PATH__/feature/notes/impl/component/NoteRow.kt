package __APP_ID__.feature.notes.impl.component

import __APP_ID__.core.model.Note
import __APP_ID__.feature.notes.impl.R
import androidx.compose.material3.ListItem
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource

@Composable
internal fun NoteRow(note: Note, onDelete: () -> Unit, modifier: Modifier = Modifier) {
    ListItem(
        modifier = modifier,
        trailingContent = {
            TextButton(onClick = onDelete) { Text(stringResource(R.string.notes_delete)) }
        },
    ) {
        Text(note.text)
    }
}
