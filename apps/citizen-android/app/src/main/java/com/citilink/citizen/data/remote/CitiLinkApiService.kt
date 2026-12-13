package com.citilink.citizen.data.remote

import com.google.gson.annotations.SerializedName
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Path

data class ApiHealthResponse(
    @SerializedName("status") val status: String,
    @SerializedName("project") val project: String? = null,
    @SerializedName("version") val version: String? = null
)

data class ApiBookingRequest(
    @SerializedName("route_id") val routeId: String,
    @SerializedName("from_stop") val fromStop: String,
    @SerializedName("to_stop") val toStop: String,
    @SerializedName("passenger_count") val passengerCount: Int,
    @SerializedName("is_senior_citizen") val isSeniorCitizen: Boolean
)

data class ApiBookingResponse(
    @SerializedName("ticket_id") val ticketId: String,
    @SerializedName("pin") val pin: String,
    @SerializedName("route_number") val routeNumber: String,
    @SerializedName("from_stop") val fromStop: String,
    @SerializedName("to_stop") val toStop: String,
    @SerializedName("passenger_count") val passengerCount: Int,
    @SerializedName("fare_paid") val farePaid: Int,
    @SerializedName("status") val status: String,
    @SerializedName("created_at") val createdAt: String? = null
)

data class ApiBusTelemetry(
    @SerializedName("bus_id") val busId: String,
    @SerializedName("fleet_number") val fleetNumber: String,
    @SerializedName("bus_number") val busNumber: String,
    @SerializedName("eta_minutes") val etaMinutes: Int,
    @SerializedName("occupancy_percent") val occupancyPercent: Int,
    @SerializedName("available_seats") val availableSeats: Int,
    @SerializedName("next_stop") val nextStop: String,
    @SerializedName("is_electric") val isElectric: Boolean
)

data class ApiRouteCorridorResponse(
    @SerializedName("route_id") val routeId: String,
    @SerializedName("corridor_code") val corridorCode: String? = null,
    @SerializedName("route_name") val routeName: String? = null,
    @SerializedName("active_buses_count") val activeBusesCount: Int = 0,
    @SerializedName("buses") val buses: List<ApiBusTelemetry> = emptyList()
)

data class ApiSosTriggerRequest(
    @SerializedName("latitude") val latitude: Double,
    @SerializedName("longitude") val longitude: Double,
    @SerializedName("user_id") val userId: String? = null,
    @SerializedName("trip_run_id") val tripRunId: String? = null,
    @SerializedName("bus_id") val busId: String? = null,
    @SerializedName("notes") val notes: String = "Emergency SOS triggered by citizen passenger"
)

data class ApiSosAlertResponse(
    @SerializedName("id") val id: String,
    @SerializedName("status") val status: String,
    @SerializedName("bus_registration") val busRegistration: String? = null,
    @SerializedName("bus_fleet_number") val busFleetNumber: String? = null,
    @SerializedName("route_number") val routeNumber: String? = null,
    @SerializedName("route_name") val routeName: String? = null,
    @SerializedName("latitude") val latitude: Double,
    @SerializedName("longitude") val longitude: Double,
    @SerializedName("notes") val notes: String? = null,
    @SerializedName("created_at") val createdAt: String? = null
)

data class ApiDynamicColorRing(
    @SerializedName("epoch_index") val epochIndex: String,
    @SerializedName("primary_color") val primaryColor: String,
    @SerializedName("secondary_color") val secondaryColor: String,
    @SerializedName("color_name") val colorName: String,
    @SerializedName("server_timestamp") val serverTimestamp: String
)

data class ApiDigitalPassDetailResponse(
    @SerializedName("id") val id: String,
    @SerializedName("pass_number") val passNumber: String,
    @SerializedName("pass_type") val passType: String,
    @SerializedName("institution_name") val institutionName: String? = null,
    @SerializedName("status") val status: String,
    @SerializedName("valid_from") val validFrom: String? = null,
    @SerializedName("valid_until") val validUntil: String? = null,
    @SerializedName("price_paid") val pricePaid: Double? = null,
    @SerializedName("user_name") val userName: String? = null,
    @SerializedName("user_phone") val userPhone: String? = null,
    @SerializedName("remaining_days") val remainingDays: Int = 0,
    @SerializedName("is_active") val isActive: Boolean = false,
    @SerializedName("qr_payload") val qrPayload: String? = null,
    @SerializedName("badge_hash") val badgeHash: String? = null,
    @SerializedName("dynamic_color_ring") val dynamicColorRing: ApiDynamicColorRing? = null
)

data class ApiRouteStopDetail(
    @SerializedName("id") val id: String,
    @SerializedName("stop_id") val stopId: String,
    @SerializedName("stop_name") val stopName: String,
    @SerializedName("stop_code") val stopCode: String,
    @SerializedName("sequence_order") val sequenceOrder: Int,
    @SerializedName("distance_from_origin_km") val distanceFromOriginKm: Double,
    @SerializedName("stage_fare_inr") val stageFareInr: Double,
    @SerializedName("latitude") val latitude: Double,
    @SerializedName("longitude") val longitude: Double
)

data class ApiRouteDetailResponse(
    @SerializedName("id") val id: String,
    @SerializedName("route_number") val routeNumber: String,
    @SerializedName("name") val name: String,
    @SerializedName("direction") val direction: String,
    @SerializedName("corridor_code") val corridorCode: String? = null,
    @SerializedName("base_fare") val baseFare: Double = 10.0,
    @SerializedName("stops") val stops: List<ApiRouteStopDetail> = emptyList()
)

interface CitiLinkApiService {

    @GET("api/v1/health")
    suspend fun checkHealth(): ApiHealthResponse

    @POST("api/v1/tickets/book")
    suspend fun bookTicket(@Body request: ApiBookingRequest): ApiBookingResponse

    @GET("api/v1/routes/{route_id}/live")
    suspend fun getLiveRouteCorridor(@Path("route_id") routeId: String): ApiRouteCorridorResponse

    @GET("api/v1/routes")
    suspend fun listRoutes(): List<ApiRouteDetailResponse>

    @POST("api/v1/sos/trigger")
    suspend fun triggerSos(@Body request: ApiSosTriggerRequest): ApiSosAlertResponse

    @GET("api/v1/passes/my")
    suspend fun getMyPasses(): List<ApiDigitalPassDetailResponse>
}
