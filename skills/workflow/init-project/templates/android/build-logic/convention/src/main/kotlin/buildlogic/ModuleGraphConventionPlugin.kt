package buildlogic

import com.jraska.module.graph.assertion.GraphRulesExtension
import org.gradle.api.Plugin
import org.gradle.api.Project
import org.gradle.kotlin.dsl.configure

class ModuleGraphConventionPlugin : Plugin<Project> {
    override fun apply(target: Project) {
        with(target) {
            pluginManager.apply("com.jraska.module.graph.assertion")
            extensions.configure<GraphRulesExtension> {
                maxHeight = MAX_HEIGHT
                configurations = setOf("api", "implementation")
                restricted = arrayOf(
                    ":core:.* -X> :feature:.*",
                    ":core:.* -X> :app",
                    ":feature:.*:api -X> :feature:.*",
                    ":feature:.*:impl -X> :feature:.*:impl",
                    ":feature:.* -X> :core:database",
                    ":feature:.* -X> :core:network",
                )
            }
        }
    }

    private companion object {
        const val MAX_HEIGHT = 6
    }
}
