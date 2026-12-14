plugins {
    id("convention.android.library")
    id("convention.android.compose")
}

dependencies {
    api(libs.androidx.compose.material3)
    api(libs.androidx.compose.ui)
}
