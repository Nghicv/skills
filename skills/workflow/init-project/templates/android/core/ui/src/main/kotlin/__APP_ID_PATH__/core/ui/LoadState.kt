package __APP_ID__.core.ui

import __APP_ID__.core.common.AppError

sealed interface LoadState<out T> {
    data object Loading : LoadState<Nothing>

    data class Loaded<T>(val value: T) : LoadState<T>

    data class Failed(val error: AppError) : LoadState<Nothing>
}
