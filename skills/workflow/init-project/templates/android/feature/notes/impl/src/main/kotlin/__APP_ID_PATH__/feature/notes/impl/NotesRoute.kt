package __APP_ID__.feature.notes.impl

import __APP_ID__.core.ui.ObserveEffects
import __APP_ID__.core.ui.messageRes
import androidx.compose.material3.SnackbarHostState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.platform.LocalResources
import androidx.hilt.lifecycle.viewmodel.compose.hiltViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle

@Composable
internal fun NotesRoute(viewModel: NotesViewModel = hiltViewModel()) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    val snackbar = remember { SnackbarHostState() }
    val resources = LocalResources.current
    ObserveEffects(viewModel.effects) { effect ->
        when (effect) {
            is NotesEffect.ShowError -> snackbar.showSnackbar(resources.getString(effect.error.messageRes()))
        }
    }
    NotesScreen(state = state, snackbar = snackbar, onAction = viewModel::onAction)
}
