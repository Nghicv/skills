package __APP_ID__.core.common

import java.util.UUID

fun interface IdGenerator {
    fun next(): String
}

object UuidGenerator : IdGenerator {
    override fun next(): String = UUID.randomUUID().toString()
}
