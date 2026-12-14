package __APP_ID__.core.ui

import __APP_ID__.core.common.AppError
import androidx.annotation.StringRes

@StringRes
fun AppError.messageRes(): Int = when (this) {
    AppError.Network -> R.string.core_ui_error_network
    AppError.NotFound -> R.string.core_ui_error_not_found
    is AppError.Unexpected -> R.string.core_ui_error_unexpected
}
