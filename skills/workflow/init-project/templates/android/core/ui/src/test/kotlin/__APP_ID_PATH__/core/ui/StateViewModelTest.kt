package __APP_ID__.core.ui

import __APP_ID__.core.testing.MainDispatcherRule
import app.cash.turbine.test
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test

class StateViewModelTest {
    @get:Rule
    val mainDispatcherRule = MainDispatcherRule()

    private val viewModel = CounterViewModel()

    @Test
    fun `actions update state`() {
        viewModel.onAction(CounterAction.Increment)
        viewModel.onAction(CounterAction.Increment)

        assertEquals(CounterState(count = 2), viewModel.state.value)
    }

    @Test
    fun `effects are delivered once in order`() = runTest {
        viewModel.effects.test {
            viewModel.onAction(CounterAction.Announce)
            viewModel.onAction(CounterAction.Announce)

            assertEquals(CounterEffect.Announced, awaitItem())
            assertEquals(CounterEffect.Announced, awaitItem())
        }
    }
}

private data class CounterState(val count: Int = 0) : UiState

private enum class CounterAction : UiAction { Increment, Announce }

private enum class CounterEffect : UiEffect { Announced }

private class CounterViewModel : StateViewModel<CounterState, CounterAction, CounterEffect>(CounterState()) {
    override fun onAction(action: CounterAction) = when (action) {
        CounterAction.Increment -> updateState { copy(count = count + 1) }
        CounterAction.Announce -> sendEffect(CounterEffect.Announced)
    }
}
