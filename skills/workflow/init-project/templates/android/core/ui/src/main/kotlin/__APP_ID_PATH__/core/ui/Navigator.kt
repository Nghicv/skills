package __APP_ID__.core.ui

import androidx.navigation3.runtime.NavKey

interface Navigator {
    fun navigate(key: NavKey)

    fun back()
}
