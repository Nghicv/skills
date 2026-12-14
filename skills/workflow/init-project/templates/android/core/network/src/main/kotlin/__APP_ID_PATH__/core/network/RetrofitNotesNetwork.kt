package __APP_ID__.core.network

import retrofit2.http.GET
import javax.inject.Inject

internal interface NotesApi {
    @GET("notes")
    suspend fun notes(): List<NetworkNote>
}

internal class RetrofitNotesNetwork @Inject constructor(private val api: NotesApi) : NotesNetworkDataSource {
    override suspend fun fetchNotes(): List<NetworkNote> = api.notes()
}
