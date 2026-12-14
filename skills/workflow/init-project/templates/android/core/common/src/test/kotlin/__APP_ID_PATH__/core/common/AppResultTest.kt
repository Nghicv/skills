package __APP_ID__.core.common

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test
import java.io.IOException
import kotlin.coroutines.cancellation.CancellationException

class AppResultTest {
    @Test
    fun `a value becomes Ok`() {
        assertEquals(AppResult.Ok(42), appResultOf { 42 })
    }

    @Test
    fun `an IOException becomes a network error`() {
        assertEquals(AppResult.Err(AppError.Network), appResultOf { throw IOException("offline") })
    }

    @Test
    fun `any other exception becomes an unexpected error`() {
        val failure = IllegalStateException("boom")

        assertEquals(AppResult.Err(AppError.Unexpected(failure)), appResultOf { throw failure })
    }

    @Test
    fun `cancellation is rethrown`() {
        assertThrows(CancellationException::class.java) {
            appResultOf { throw CancellationException("cancelled") }
        }
    }
}
