plugins {
    id("convention.android.library")
    id("convention.android.compose")
}

dependencies {
    api(projects.core.common)
    api(libs.androidx.navigation3.runtime)
    api(libs.androidx.lifecycle.viewmodel.compose)
    api(libs.androidx.lifecycle.runtime.compose)
    implementation(libs.androidx.compose.ui)

    testImplementation(projects.core.testing)
}
