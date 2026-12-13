package com.citilink.etm.data.remote

import com.google.gson.annotations.SerializedName

// --- Auth DTOs ---
data class ConductorLoginRequest(
    @SerializedName("employee_id") val employeeId: String,
    @SerializedName("pin") val pin: String
)

data class ConductorLoginResponse(
    @SerializedName("access_token") val accessToken: String,
    @SerializedName("token_type") val tokenType: String,
    @SerializedName("role") val role: String
)

// --- Setup DTOs ---
data class BusDto(
    @SerializedName("id") val id: String,
    @SerializedName("registration_number") val registrationNumber: String,
    @SerializedName("fleet_number") val fleetNumber: String,
    @SerializedName("is_electric") val isElectric: Boolean,
    @SerializedName("seated_capacity") val seatedCapacity: Int,
    @SerializedName("standing_capacity") val standingCapacity: Int,
    @SerializedName("total_capacity") val totalCapacity: Int
)

data class StopBriefDto(
    @SerializedName("id") val id: String,
    @SerializedName("name") val name: String,
    @SerializedName("code") val code: String,
    @SerializedName("sequence_order") val sequenceOrder: Int,
    @SerializedName("distance_from_origin_km") val distanceFromOriginKm: Double
)

data class RouteDto(
    @SerializedName("id") val id: String,
    @SerializedName("route_number") val routeNumber: String,
    @SerializedName("name") val name: String,
    @SerializedName("corridor_code") val corridorCode: String,
    @SerializedName("direction") val direction: String,
    @SerializedName("base_fare") val baseFare: Double,
    @SerializedName("fare_per_km") val farePerKm: Double,
    @SerializedName("stops") val stops: List<StopBriefDto>
)

data class ConductorSetupResponse(
    @SerializedName("conductor_name") val conductorName: String,
    @SerializedName("employee_id") val employeeId: String,
    @SerializedName("depot_name") val depotName: String,
    @SerializedName("buses") val buses: List<BusDto>,
    @SerializedName("routes") val routes: List<RouteDto>
)

// --- Trip Start DTOs ---
data class TripStartRequest(
    @SerializedName("bus_id") val busId: String,
    @SerializedName("route_id") val routeId: String,
    @SerializedName("direction") val direction: String = "UP"
)

data class TripStartResponse(
    @SerializedName("trip_run_id") val tripRunId: String,
    @SerializedName("bus_id") val busId: String,
    @SerializedName("route_id") val routeId: String,
    @SerializedName("bus_registration") val busRegistration: String,
    @SerializedName("bus_fleet") val busFleet: String,
    @SerializedName("route_number") val routeNumber: String,
    @SerializedName("route_name") val routeName: String,
    @SerializedName("direction") val direction: String,
    @SerializedName("current_occupancy") val currentOccupancy: Int,
    @SerializedName("total_capacity") val totalCapacity: Int,
    @SerializedName("started_at") val startedAt: String,
    @SerializedName("manifest_count") val manifestCount: Int
)

// --- Manifest DTOs ---
data class ManifestTicketDto(
    @SerializedName("ticket_id") val ticketId: String,
    @SerializedName("ticket_number") val ticketNumber: String,
    @SerializedName("allocated_pin") val allocatedPin: String?,
    @SerializedName("is_senior_pool") val isSeniorPool: Boolean,
    @SerializedName("passenger_name") val passengerName: String,
    @SerializedName("passenger_phone") val passengerPhone: String,
    @SerializedName("passenger_count") val passengerCount: Int,
    @SerializedName("from_stop_id") val fromStopId: String,
    @SerializedName("from_stop_name") val fromStopName: String,
    @SerializedName("to_stop_id") val toStopId: String,
    @SerializedName("to_stop_name") val toStopName: String,
    @SerializedName("from_stop_sequence") val fromStopSequence: Int,
    @SerializedName("to_stop_sequence") val toStopSequence: Int,
    @SerializedName("fare_amount") val fareAmount: Double,
    @SerializedName("ticket_status") val ticketStatus: String,
    @SerializedName("valid_until") val validUntil: String
)

data class RouteManifestResponse(
    @SerializedName("route_id") val routeId: String,
    @SerializedName("route_number") val routeNumber: String,
    @SerializedName("total_active_tickets") val totalActiveTickets: Int,
    @SerializedName("tickets") val tickets: List<ManifestTicketDto>
)

// --- Boarding DTOs ---
data class TripBoardRequest(
    @SerializedName("trip_run_id") val tripRunId: String,
    @SerializedName("pin") val pin: String? = null,
    @SerializedName("ticket_id") val ticketId: String? = null,
    @SerializedName("current_stop_id") val currentStopId: String? = null
)

data class TripBoardResponse(
    @SerializedName("success") val success: Boolean,
    @SerializedName("message") val message: String,
    @SerializedName("ticket_id") val ticketId: String?,
    @SerializedName("ticket_number") val ticketNumber: String?,
    @SerializedName("allocated_pin") val allocatedPin: String?,
    @SerializedName("passenger_name") val passengerName: String?,
    @SerializedName("passenger_count") val passengerCount: Int = 1,
    @SerializedName("is_senior_pool") val isSeniorPool: Boolean = false,
    @SerializedName("from_stop_name") val fromStopName: String? = null,
    @SerializedName("to_stop_name") val toStopName: String? = null,
    @SerializedName("fare_amount") val fareAmount: Double? = null,
    @SerializedName("current_occupancy") val currentOccupancy: Int,
    @SerializedName("total_capacity") val totalCapacity: Int,
    @SerializedName("audio_feedback") val audioFeedback: String = "BEEP_CONFIRM"
)

// --- Cash Boarding DTOs ---
data class CashBoardRequest(
    @SerializedName("trip_run_id") val tripRunId: String,
    @SerializedName("from_stop_id") val fromStopId: String,
    @SerializedName("to_stop_id") val toStopId: String,
    @SerializedName("passenger_count") val passengerCount: Int = 1,
    @SerializedName("is_senior") val isSenior: Boolean = false
)

data class CashBoardResponse(
    @SerializedName("success") val success: Boolean,
    @SerializedName("ticket_id") val ticketId: String,
    @SerializedName("ticket_number") val ticketNumber: String,
    @SerializedName("fare_amount") val fareAmount: Double,
    @SerializedName("passenger_count") val passengerCount: Int,
    @SerializedName("current_occupancy") val currentOccupancy: Int,
    @SerializedName("total_capacity") val totalCapacity: Int,
    @SerializedName("soundbox_message") val soundboxMessage: String
)

// --- Dynamic UPI QR DTOs ---
data class UpiQrGenerateRequest(
    @SerializedName("trip_run_id") val tripRunId: String,
    @SerializedName("from_stop_id") val fromStopId: String,
    @SerializedName("to_stop_id") val toStopId: String,
    @SerializedName("passenger_count") val passengerCount: Int = 1,
    @SerializedName("is_senior") val isSenior: Boolean = false
)

data class UpiQrGenerateResponse(
    @SerializedName("txn_id") val txnId: String,
    @SerializedName("fare_amount") val fareAmount: Double,
    @SerializedName("passenger_count") val passengerCount: Int,
    @SerializedName("upi_intent_url") val upiIntentUrl: String,
    @SerializedName("expires_in_seconds") val expiresInSeconds: Int
)

data class UpiStatusResponse(
    @SerializedName("txn_id") val txnId: String,
    @SerializedName("status") val status: String, // PENDING, PAID
    @SerializedName("ticket_id") val ticketId: String?,
    @SerializedName("ticket_number") val ticketNumber: String?,
    @SerializedName("fare_amount") val fareAmount: Double,
    @SerializedName("passenger_count") val passengerCount: Int,
    @SerializedName("current_occupancy") val currentOccupancy: Int?,
    @SerializedName("soundbox_message") val soundboxMessage: String?
)

// --- Pass Verification DTOs ---
data class ConductorPassVerifyRequest(
    @SerializedName("qr_payload") val qrPayload: String? = null,
    @SerializedName("pass_number") val passNumber: String? = null
)

data class ConductorPassVerifyResponse(
    @SerializedName("is_valid") val isValid: Boolean,
    @SerializedName("status") val status: String,
    @SerializedName("message") val message: String,
    @SerializedName("pass_id") val passId: String?,
    @SerializedName("pass_number") val passNumber: String?,
    @SerializedName("passenger_name") val passengerName: String?,
    @SerializedName("passenger_phone") val passengerPhone: String?,
    @SerializedName("pass_type") val passType: String?,
    @SerializedName("institution_name") val institutionName: String?,
    @SerializedName("student_id_url") val studentIdUrl: String?,
    @SerializedName("valid_from") val validFrom: String?,
    @SerializedName("valid_until") val validUntil: String?,
    @SerializedName("remaining_days") val remainingDays: Int = 0
)

// --- Offline Sync DTOs ---
data class OfflineSyncEventDto(
    @SerializedName("client_event_id") val clientEventId: String,
    @SerializedName("event_type") val eventType: String,
    @SerializedName("ticket_id") val ticketId: String?,
    @SerializedName("pin") val pin: String?,
    @SerializedName("from_stop_id") val fromStopId: String,
    @SerializedName("to_stop_id") val toStopId: String?,
    @SerializedName("passenger_count") val passengerCount: Int,
    @SerializedName("fare_amount") val fareAmount: Double?,
    @SerializedName("is_senior") val isSenior: Boolean,
    @SerializedName("device_timestamp") val deviceTimestamp: String
)

data class OfflineSyncRequest(
    @SerializedName("trip_run_id") val tripRunId: String,
    @SerializedName("events") val events: List<OfflineSyncEventDto>
)

data class OfflineSyncResponse(
    @SerializedName("success") val success: Boolean,
    @SerializedName("synced_count") val syncedCount: Int,
    @SerializedName("skipped_count") val skippedCount: Int,
    @SerializedName("current_occupancy") val currentOccupancy: Int,
    @SerializedName("synced_client_event_ids") val syncedClientEventIds: List<String>
)
