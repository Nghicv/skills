package __APP_ID__.core.testing

import __APP_ID__.core.common.Clock

class TestClock(var nowMillis: Long = 0L) : Clock {
    override fun nowMillis(): Long = nowMillis
}
