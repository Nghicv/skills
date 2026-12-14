package __APP_ID__.core.network

interface NotesNetworkDataSource {
    suspend fun fetchNotes(): List<NetworkNote>
}
