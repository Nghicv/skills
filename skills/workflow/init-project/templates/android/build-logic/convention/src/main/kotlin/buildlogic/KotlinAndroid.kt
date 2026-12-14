package buildlogic

import com.android.build.api.dsl.CommonExtension
import org.gradle.api.Project
import org.gradle.api.plugins.JavaPluginExtension
import org.gradle.api.tasks.testing.Test
import org.gradle.jvm.toolchain.JavaLanguageVersion
import org.gradle.jvm.toolchain.JavaToolchainService
import org.gradle.kotlin.dsl.configure
import org.gradle.kotlin.dsl.getByType
import org.gradle.kotlin.dsl.withType
import org.jetbrains.kotlin.gradle.dsl.JvmTarget
import org.jetbrains.kotlin.gradle.tasks.KotlinCompile

internal fun Project.configureKotlinAndroid(extension: CommonExtension) {
    extension.apply {
        compileSdk {
            version = release(AndroidSdk.COMPILE) { minorApiLevel = AndroidSdk.COMPILE_MINOR }
        }
        defaultConfig.apply {
            minSdk { version = release(AndroidSdk.MIN) }
        }
        compileOptions.apply {
            sourceCompatibility = AndroidSdk.JAVA
            targetCompatibility = AndroidSdk.JAVA
        }
        testOptions.apply {
            unitTests.isIncludeAndroidResources = true
            unitTests.isReturnDefaultValues = true
        }
    }
    configureKotlinCompiler()
}

internal fun Project.configureKotlinJvm() {
    extensions.configure<JavaPluginExtension> {
        sourceCompatibility = AndroidSdk.JAVA
        targetCompatibility = AndroidSdk.JAVA
    }
    configureKotlinCompiler()
}

private fun Project.configureKotlinCompiler() {
    val toolchains = extensions.getByType<JavaToolchainService>()
    tasks.withType<Test>().configureEach {
        failOnNoDiscoveredTests.set(false)
        javaLauncher.set(toolchains.launcherFor { languageVersion.set(JavaLanguageVersion.of(AndroidSdk.TEST_JAVA)) })
    }
    tasks.withType<KotlinCompile>().configureEach {
        compilerOptions {
            jvmTarget.set(JvmTarget.JVM_17)
            allWarningsAsErrors.set(true)
        }
    }
}

internal fun Project.namespaceFor(): String = "__APP_ID__" + path.replace(':', '.').replace('-', '_')
