plugins {
    id("convention.android.library")
    id("convention.hilt")
}

dependencies {
    api(projects.core.model)
    api(projects.core.common)
    implementation(projects.core.database)
    implementation(projects.core.network)
}
