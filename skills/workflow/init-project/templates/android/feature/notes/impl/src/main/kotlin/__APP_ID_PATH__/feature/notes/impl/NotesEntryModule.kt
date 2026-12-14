package __APP_ID__.feature.notes.impl

import __APP_ID__.core.ui.EntryProviderInstaller
import __APP_ID__.feature.notes.api.NotesKey
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.android.components.ActivityRetainedComponent
import dagger.multibindings.IntoSet

@Module
@InstallIn(ActivityRetainedComponent::class)
object NotesEntryModule {
    @Provides
    @IntoSet
    fun notesEntry(): EntryProviderInstaller = {
        entry<NotesKey> { NotesRoute() }
    }
}
