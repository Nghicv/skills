package __APP_ID__.core.common

import java.io.IOException
import kotlin.coroutines.cancellation.CancellationException

sealed interface AppError {
    data object Network : AppError

    data object NotFound : AppError

    data class Unexpected(val cause: Throwable) : AppError
}

sealed interface AppResult<out T> {
    data class Ok<T>(val value: T) : AppResult<T>

    data class Err(val error: AppError) : AppResult<Nothing>
}

@Suppress("TooGenericExceptionCaught", "SwallowedException", "RethrowCaughtException")
inline fun <T> appResultOf(block: () -> T): AppResult<T> = try {
    AppResult.Ok(block())
} catch (e: CancellationException) {
    throw e
} catch (e: IOException) {
    AppResult.Err(AppError.Network)
} catch (e: Exception) {
    AppResult.Err(AppError.Unexpected(e))
}
