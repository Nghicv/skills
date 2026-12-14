package __APP_ID__.core.data

import __APP_ID__.core.common.AppDispatchers
import __APP_ID__.core.common.Clock
import __APP_ID__.core.common.Dispatcher
import __APP_ID__.core.common.IdGenerator
import __APP_ID__.core.common.SystemClock
import __APP_ID__.core.common.UuidGenerator
import dagger.Binds
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.Dispatchers

@Module
@InstallIn(SingletonComponent::class)
internal interface DataModule {
    @Binds
    fun bindNotesRepository(repository: OfflineFirstNotesRepository): NotesRepository
}

@Module
@InstallIn(SingletonComponent::class)
internal object PlatformModule {
    @Provides
    fun provideClock(): Clock = SystemClock

    @Provides
    fun provideIdGenerator(): IdGenerator = UuidGenerator

    @Provides
    @Dispatcher(AppDispatchers.IO)
    fun provideIoDispatcher(): CoroutineDispatcher = Dispatchers.IO

    @Provides
    @Dispatcher(AppDispatchers.Default)
    fun provideDefaultDispatcher(): CoroutineDispatcher = Dispatchers.Default
}
