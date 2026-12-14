package __APP_ID__.feature.notes.impl

import __APP_ID__.core.common.AppError
import __APP_ID__.core.designsystem.AppTheme
import __APP_ID__.core.model.Note
import __APP_ID__.core.ui.LoadState
import androidx.compose.material3.SnackbarHostState
import androidx.compose.ui.test.junit4.v2.createComposeRule
import androidx.compose.ui.test.onRoot
import androidx.test.ext.junit.runners.AndroidJUnit4
import com.github.takahirom.roborazzi.captureRoboImage
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

@RunWith(AndroidJUnit4::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(qualifiers = "w411dp-h891dp-xxhdpi")
class NotesScreenScreenshotTest {
    @get:Rule
    val composeRule = createComposeRule()

    @Test
    fun loaded() = capture(
        NotesState(
            notes = LoadState.Loaded(
                listOf(
                    Note(id = "1", text = "Buy milk", createdAtMillis = 0),
                    Note(id = "2", text = "Call the bank", createdAtMillis = 0),
                ),
            ),
            draft = "Water the plants",
        ),
    )

    @Test
    fun empty() = capture(NotesState(notes = LoadState.Loaded(emptyList())))

    @Test
    fun failed() = capture(NotesState(notes = LoadState.Failed(AppError.Network)))

    private fun capture(state: NotesState) {
        composeRule.setContent {
            AppTheme(darkTheme = false) {
                NotesScreen(state = state, snackbar = SnackbarHostState(), onAction = {})
            }
        }
        composeRule.onRoot().captureRoboImage()
    }
}
