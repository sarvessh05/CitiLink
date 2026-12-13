package com.citilink.citizen.data

import android.content.Context
import com.citilink.citizen.data.local.CachedPass
import com.citilink.citizen.data.local.CitizenLocalStore
import com.citilink.citizen.data.local.FavoriteCommute
import com.citilink.citizen.data.remote.ApiBookingRequest
import com.citilink.citizen.data.remote.ApiClient
import com.citilink.citizen.data.remote.ApiSosAlertResponse
import com.citilink.citizen.data.remote.ApiSosTriggerRequest
import com.citilink.citizen.ui.screens.BookedTicketResult
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

object CitiLinkRepository {

    // Default to true as per Task 9.1: Live API Mode Activation
    var isLiveApiMode: Boolean = true
        private set

    private var localStore: CitizenLocalStore? = null

    fun initLocalStore(context: Context) {
        if (localStore == null) {
            localStore = CitizenLocalStore.getInstance(context)
        }
    }

    fun setLiveApiMode(enabled: Boolean) {
        isLiveApiMode = enabled
    }

    suspend fun checkBackendConnection(): Boolean = withContext(Dispatchers.IO) {
        try {
            val response = ApiClient.service.checkHealth()
            response.status == "healthy" || response.status == "ok"
        } catch (e: Exception) {
            false
        }
    }

    suspend fun getLiveRouteCorridorBuses(routeId: String = "route_12"): List<BusArrival> = withContext(Dispatchers.IO) {
        if (isLiveApiMode) {
            try {
                val corridor = ApiClient.service.getLiveRouteCorridor(routeId)
                if (corridor.buses.isNotEmpty()) {
                    return@withContext corridor.buses.map { apiBus ->
                        BusArrival(
                            id = apiBus.busId,
                            busNumber = apiBus.busNumber,
                            fleetNumber = apiBus.fleetNumber,
                            routeNumber = "Route 12",
                            routeName = "CBS ➔ Panchavati",
                            destination = "Panchavati / Nimani",
                            etaMinutes = apiBus.etaMinutes,
                            totalSeats = 52,
                            availableSeats = apiBus.availableSeats,
                            occupancyPercent = apiBus.occupancyPercent,
                            isElectricBus = apiBus.isElectric,
                            nextStopName = apiBus.nextStop
                        )
                    }
                }
            } catch (e: Exception) {
                // Fallback to local cached data if live API call fails or server is offline
            }
        }
        return@withContext NashikTransitRepository.HUB_CBS.liveBuses
    }

    suspend fun bookCorridorTicket(
        routeId: String = "route_12",
        fromStop: String,
        toStop: String,
        passengerCount: Int,
        isSeniorCitizen: Boolean,
        paymentMode: String
    ): BookedTicketResult = withContext(Dispatchers.IO) {
        val baseFare = if (toStop.contains("Panchavati")) 20 else 15
        val totalFare = baseFare * passengerCount

        if (isLiveApiMode) {
            try {
                val apiResponse = ApiClient.service.bookTicket(
                    ApiBookingRequest(
                        routeId = routeId,
                        fromStop = fromStop,
                        toStop = toStop,
                        passengerCount = passengerCount,
                        isSeniorCitizen = isSeniorCitizen
                    )
                )

                val result = BookedTicketResult(
                    pin = apiResponse.pin,
                    routeNumber = apiResponse.routeNumber,
                    fromStop = apiResponse.fromStop,
                    toStop = apiResponse.toStop,
                    passengerCount = apiResponse.passengerCount,
                    isSeniorCitizen = isSeniorCitizen,
                    farePaid = apiResponse.farePaid,
                    paymentMode = paymentMode
                )
                localStore?.saveActiveTicket(result)
                return@withContext result
            } catch (e: Exception) {
                // Fallback seamlessly to offline generated PIN
            }
        }

        // Offline / Demo Mode Generation
        val fallbackPin = if (isSeniorCitizen) "42" else "142"
        val fallbackResult = BookedTicketResult(
            pin = fallbackPin,
            routeNumber = "Route 12",
            fromStop = fromStop,
            toStop = toStop,
            passengerCount = passengerCount,
            isSeniorCitizen = isSeniorCitizen,
            farePaid = totalFare,
            paymentMode = paymentMode
        )
        localStore?.saveActiveTicket(fallbackResult)
        return@withContext fallbackResult
    }

    suspend fun triggerEmergencySos(
        latitude: Double = 19.9975,
        longitude: Double = 73.7898,
        busId: String? = null,
        notes: String = "In-transit Emergency SOS beacon activated"
    ): ApiSosAlertResponse = withContext(Dispatchers.IO) {
        if (isLiveApiMode) {
            try {
                val request = ApiSosTriggerRequest(
                    latitude = latitude,
                    longitude = longitude,
                    busId = busId,
                    notes = notes
                )
                return@withContext ApiClient.service.triggerSos(request)
            } catch (e: Exception) {
                // Fallback to local simulated SOS response
            }
        }

        return@withContext ApiSosAlertResponse(
            id = "sos_${System.currentTimeMillis()}",
            status = "TRIGGERED",
            busRegistration = "MH-15-GV-0101",
            busFleetNumber = "ETM-04",
            routeNumber = "Route 12",
            routeName = "CBS ➔ Panchavati Corridor",
            latitude = latitude,
            longitude = longitude,
            notes = notes,
            createdAt = "Just now"
        )
    }

    fun getActiveLocalTicket(): BookedTicketResult? {
        return localStore?.getActiveTicket()
    }

    fun savePass(pass: CachedPass) {
        localStore?.savePass(pass)
    }

    fun getActivePass(): CachedPass? {
        return localStore?.getActivePass()
    }

    fun getFavoriteCommutes(spiritualOnly: Boolean = false): List<FavoriteCommute> {
        val list = localStore?.getFavorites(spiritualOnly)
        if (!list.isNullOrEmpty()) {
            return list
        }
        // Fallback default Nashik items if DB query empty
        return if (spiritualOnly) {
            listOf(
                FavoriteCommute("hot_trimbak", "Trimbakeshwar Jyotirlinga", "CBS Central Stand 1", "Trimbakeshwar Temple Stand", "Route 166 Express", 35, true),
                FavoriteCommute("hot_ramkund", "Panchavati Heritage Loop", "CBS Central Bus Stand", "Ramkund Godavari Ghat", "Route 12 Heritage", 10, true)
            )
        } else {
            listOf(
                FavoriteCommute("fav_kthm", "College Commute", "CBS West Stand 3", "K.T.H.M. College (Gangapur Rd)", "Route 12", 10, false),
                FavoriteCommute("fav_midc", "Workplace Commute", "CBS Takkar Bazaar", "Ambad MIDC Industrial Area", "Route 201 Express", 25, false),
                FavoriteCommute("fav_stn", "Train Shuttle", "CBS Central Bus Stand", "Nashik Road Railway Station", "Route 101 Shuttle", 15, false)
            )
        }
    }
}
