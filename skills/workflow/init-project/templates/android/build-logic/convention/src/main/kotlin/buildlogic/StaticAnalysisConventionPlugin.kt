package buildlogic

import org.gradle.api.Plugin
import org.gradle.api.Project
import org.gradle.api.artifacts.Configuration
import org.gradle.api.tasks.JavaExec
import org.gradle.kotlin.dsl.dependencies
import org.gradle.kotlin.dsl.register

class StaticAnalysisConventionPlugin : Plugin<Project> {
    override fun apply(target: Project) {
        with(target) {
            pluginManager.apply("base")
            val ktlint = toolClasspath("ktlint", "ktlint-cli")
            val detekt = toolClasspath("detekt", "detekt-cli")
            registerKtlint("ktlintCheck", "Checks Kotlin style with ktlint.", ktlint, emptyList())
            registerKtlint("ktlintFormat", "Fixes Kotlin style with ktlint.", ktlint, listOf("--format"))
            val detektTask = tasks.register<JavaExec>("detekt") {
                group = "verification"
                description = "Runs detekt size, complexity and comment rules on every module."
                classpath = detekt
                mainClass.set("io.gitlab.arturbosch.detekt.cli.Main")
                workingDir = rootDir
                args(
                    "--input",
                    SOURCE_ROOTS.joinToString(","),
                    "--config",
                    "config/detekt.yml",
                    "--build-upon-default-config",
                    "--excludes",
                    "**/build/**",
                    "--parallel",
                )
            }
            tasks.named("check") { dependsOn("ktlintCheck", detektTask) }
        }
    }

    private fun Project.toolClasspath(name: String, alias: String): Configuration =
        configurations.create(name) { isCanBeConsumed = false }.also { configuration ->
            val tool = libs.library(alias).get()
            dependencies { add(configuration.name, "${tool.group}:${tool.name}:${tool.version}:all@jar") }
        }

    private fun Project.registerKtlint(name: String, text: String, classpath: Configuration, extra: List<String>) {
        tasks.register<JavaExec>(name) {
            group = "verification"
            description = text
            this.classpath = classpath
            mainClass.set("io.github.ktlint.core.Main")
            workingDir = rootDir
            args(extra + listOf("--relative", "**/*.kt", "**/*.kts", "!**/build/**"))
        }
    }

    private companion object {
        val SOURCE_ROOTS = listOf("app", "core", "feature", "architecture-test", "build-logic")
    }
}
