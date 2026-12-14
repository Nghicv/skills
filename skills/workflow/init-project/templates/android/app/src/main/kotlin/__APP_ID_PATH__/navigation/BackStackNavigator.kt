package __APP_ID__.navigation

import __APP_ID__.core.ui.Navigator
import androidx.navigation3.runtime.NavBackStack
import androidx.navigation3.runtime.NavKey

class BackStackNavigator(private val backStack: NavBackStack<NavKey>) : Navigator {
    override fun navigate(key: NavKey) {
        backStack.add(key)
    }

    override fun back() {
        if (backStack.size > 1) backStack.removeAt(backStack.lastIndex)
    }
}
