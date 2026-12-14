plugins {
    `kotlin-dsl`
}

group = "buildlogic"

dependencies {
    implementation(libs.android.gradlePlugin)
    implementation(libs.kotlin.gradlePlugin)
    implementation(libs.compose.gradlePlugin)
    implementation(libs.serialization.gradlePlugin)
    implementation(libs.ksp.gradlePlugin)
    implementation(libs.hilt.gradlePlugin)
    implementation(libs.room.gradlePlugin)
    implementation(libs.roborazzi.gradlePlugin)
    implementation(libs.moduleGraphAssertion.gradlePlugin)
}

gradlePlugin {
    plugins {
        register("androidApplication") {
            id = "convention.android.application"
            implementationClass = "buildlogic.AndroidApplicationConventionPlugin"
        }
        register("androidLibrary") {
            id = "convention.android.library"
            implementationClass = "buildlogic.AndroidLibraryConventionPlugin"
        }
        register("androidCompose") {
            id = "convention.android.compose"
            implementationClass = "buildlogic.AndroidComposeConventionPlugin"
        }
        register("featureApi") {
            id = "convention.feature.api"
            implementationClass = "buildlogic.FeatureApiConventionPlugin"
        }
        register("featureImpl") {
            id = "convention.feature.impl"
            implementationClass = "buildlogic.FeatureImplConventionPlugin"
        }
        register("jvmLibrary") {
            id = "convention.jvm.library"
            implementationClass = "buildlogic.JvmLibraryConventionPlugin"
        }
        register("hilt") {
            id = "convention.hilt"
            implementationClass = "buildlogic.HiltConventionPlugin"
        }
        register("room") {
            id = "convention.room"
            implementationClass = "buildlogic.RoomConventionPlugin"
        }
        register("screenshotTest") {
            id = "convention.screenshot-test"
            implementationClass = "buildlogic.ScreenshotTestConventionPlugin"
        }
        register("moduleGraph") {
            id = "convention.module-graph"
            implementationClass = "buildlogic.ModuleGraphConventionPlugin"
        }
        register("staticAnalysis") {
            id = "convention.static-analysis"
            implementationClass = "buildlogic.StaticAnalysisConventionPlugin"
        }
    }
}
