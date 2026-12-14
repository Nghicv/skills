package buildlogic

import org.gradle.api.JavaVersion

internal object AndroidSdk {
    const val COMPILE = 37
    const val COMPILE_MINOR = 1
    const val TARGET = 37
    const val MIN = 26
    const val TEST_JAVA = 21
    val JAVA: JavaVersion = JavaVersion.VERSION_17
}
