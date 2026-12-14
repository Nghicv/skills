package __APP_ID__.navigation

import __APP_ID__.feature.notes.api.NotesKey
import androidx.navigation3.runtime.NavBackStack
import androidx.navigation3.runtime.NavKey
import org.junit.Assert.assertEquals
import org.junit.Test

class BackStackNavigatorTest {
    private val backStack = NavBackStack<NavKey>(NotesKey)
    private val navigator = BackStackNavigator(backStack)

    @Test
    fun `navigate pushes the key`() {
        navigator.navigate(DetailKey)

        assertEquals(listOf(NotesKey, DetailKey), backStack.toList())
    }

    @Test
    fun `back never pops the start destination`() {
        navigator.back()

        assertEquals(listOf<NavKey>(NotesKey), backStack.toList())
    }
}

private data object DetailKey : NavKey
