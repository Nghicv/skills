package __APP_ID__.feature.notes.impl

import __APP_ID__.core.common.AppError
import __APP_ID__.core.testing.FakeNotesRepository
import __APP_ID__.core.testing.MainDispatcherRule
import __APP_ID__.core.ui.LoadState
import app.cash.turbine.test
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test

class NotesViewModelTest {
    @get:Rule
    val mainDispatcherRule = MainDispatcherRule()

    private val repository = FakeNotesRepository()
    private val viewModel by lazy { NotesViewModel(repository) }

    @Test
    fun `notes from the repository are shown`() = runTest {
        repository.add("Buy milk")

        val notes = viewModel.state.value.notes
        assertTrue(notes is LoadState.Loaded)
        assertEquals(listOf("Buy milk"), (notes as LoadState.Loaded).value.map { it.text })
    }

    @Test
    fun `adding a note clears the draft and stores the trimmed text`() = runTest {
        viewModel.onAction(NotesAction.DraftChanged("  Buy milk "))
        viewModel.onAction(NotesAction.AddClicked)

        assertEquals("", viewModel.state.value.draft)
        assertEquals(listOf("Buy milk"), repository.notes.value.map { it.text })
    }

    @Test
    fun `a blank draft is not added`() = runTest {
        viewModel.onAction(NotesAction.DraftChanged("   "))
        viewModel.onAction(NotesAction.AddClicked)

        assertEquals(emptyList<String>(), repository.notes.value.map { it.text })
    }

    @Test
    fun `a failed delete shows an error`() = runTest {
        repository.failNextWith(AppError.Network)

        viewModel.effects.test {
            viewModel.onAction(NotesAction.DeleteClicked("n1"))

            assertEquals(NotesEffect.ShowError(AppError.Network), awaitItem())
        }
    }
}
