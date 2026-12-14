plugins {
    id("convention.android.library")
    id("convention.hilt")
    id("convention.room")
}

dependencies {
    testImplementation(libs.robolectric)
    testImplementation(libs.androidx.test.core)
    testImplementation(libs.androidx.test.ext.junit)
}
