package __APP_ID__.navigation

import __APP_ID__.core.ui.EntryProviderInstaller
import __APP_ID__.feature.notes.api.NotesKey
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.lifecycle.viewmodel.navigation3.rememberViewModelStoreNavEntryDecorator
import androidx.navigation3.runtime.NavKey
import androidx.navigation3.runtime.entryProvider
import androidx.navigation3.runtime.rememberNavBackStack
import androidx.navigation3.runtime.rememberSaveableStateHolderNavEntryDecorator
import androidx.navigation3.ui.NavDisplay

@Composable
fun AppNavDisplay(installers: Set<@JvmSuppressWildcards EntryProviderInstaller>) {
    val backStack = rememberNavBackStack(NotesKey)
    val navigator = remember(backStack) { BackStackNavigator(backStack) }
    NavDisplay(
        backStack = backStack,
        onBack = navigator::back,
        entryDecorators = listOf(
            rememberSaveableStateHolderNavEntryDecorator(),
            rememberViewModelStoreNavEntryDecorator(),
        ),
        entryProvider = entryProvider<NavKey> {
            installers.forEach { install -> install(navigator) }
        },
    )
}
