package __APP_ID__.core.network

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class NetworkNote(val id: String, val text: String, @SerialName("created_at_millis") val createdAtMillis: Long)
