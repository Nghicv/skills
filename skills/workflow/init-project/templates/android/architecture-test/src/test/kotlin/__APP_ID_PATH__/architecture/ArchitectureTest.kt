package __APP_ID__.architecture

import com.lemonappdev.konsist.api.Konsist
import com.lemonappdev.konsist.api.declaration.KoFileDeclaration
import com.lemonappdev.konsist.api.ext.list.withNameEndingWith
import com.lemonappdev.konsist.api.verify.assertFalse
import com.lemonappdev.konsist.api.verify.assertTrue
import org.junit.Test

class ArchitectureTest {
    private val production = Konsist.scopeFromProduction()
    private val base = "__APP_ID__"

    @Test
    fun `state view models live in a feature impl module`() {
        production.classes()
            .filter { it.hasParentWithName("StateViewModel") }
            .assertTrue { it.residesInPackage("$base.feature..impl..") }
    }

    @Test
    fun `data and model code never touches Android Context`() {
        production.files
            .filter { it.inPackage("$base.core.data") || it.inPackage("$base.core.model") }
            .assertFalse { it.hasImport { import -> import.name == "android.content.Context" } }
    }

    @Test
    fun `database types are used only by core database and core data`() {
        production.files
            .filterNot { it.inPackage("$base.core.database") || it.inPackage("$base.core.data") }
            .assertFalse { it.hasImport { import -> import.name.startsWith("$base.core.database") } }
    }

    @Test
    fun `every view model has a test`() {
        val testClassNames = Konsist.scopeFromTest().classes().map { it.name }.toSet()
        production.classes()
            .withNameEndingWith("ViewModel")
            .filterNot { it.hasAbstractModifier }
            .assertTrue { "${it.name}Test" in testClassNames }
    }

    @Test
    fun `kotlin files stay under 400 lines`() {
        Konsist.scopeFromProject().files
            .assertTrue { it.text.lines().size <= MAX_FILE_LINES }
    }

    private fun KoFileDeclaration.inPackage(prefix: String): Boolean =
        packagee?.name?.let { it == prefix || it.startsWith("$prefix.") } == true

    private companion object {
        const val MAX_FILE_LINES = 400
    }
}
