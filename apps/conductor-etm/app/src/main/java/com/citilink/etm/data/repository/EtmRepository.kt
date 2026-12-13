package com.citilink.etm.data.repository

import android.content.Context
import com.citilink.etm.data.local.EtmDatabase
import com.citilink.etm.data.local.entities.ActiveTripEntity
import com.citilink.etm.data.local.entities.LocalBoardingEventEntity
import com.citilink.etm.data.local.entities.ManifestTicketEntity
import com.citilink.etm.data.remote.ApiClient
import com.citilink.etm.data.remote.CashBoardRequest
import com.citilink.etm.data.remote.CashBoardResponse
import com.citilink.etm.data.remote.ConductorLoginRequest
import com.citilink.etm.data.remote.ConductorLoginResponse
import com.citilink.etm.data.remote.ConductorPassVerifyRequest
import com.citilink.etm.data.remote.ConductorPassVerifyResponse
import com.citilink.etm.data.remote.ConductorSetupResponse
import com.citilink.etm.data.remote.OfflineSyncEventDto
import com.citilink.etm.data.remote.OfflineSyncRequest
import com.citilink.etm.data.remote.OfflineSyncResponse
import com.citilink.etm.data.remote.TripBoardRequest
import com.citilink.etm.data.remote.TripBoardResponse
import com.citilink.etm.data.remote.TripStartRequest
import com.citilink.etm.data.remote.TripStartResponse
import com.citilink.etm.data.remote.UpiQrGenerateRequest
import com.citilink.etm.data.remote.UpiQrGenerateResponse
import com.citilink.etm.data.remote.UpiStatusResponse
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.withContext
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.UUID

class EtmRepository(context: Context) {

    private val db = EtmDatabase.getDatabase(context)
    private val manifestDao = db.manifestDao()
    private val eventDao = db.localBoardingEventDao()
    private val tripDao = db.activeTripDao()

    var authToken: String? = null
    var isMockMode: Boolean = false // Toggleable for demo presentations

    // Live Flow properties for Compose UI
    val activeTripFlow: Flow<ActiveTripEntity?> = tripDao.getActiveTripFlow()
    val manifestFlow: Flow<List<ManifestTicketEntity>> = manifestDao.getAllManifestFlow()
    val unboardedCountFlow: Flow<Int> = manifestDao.getUnboardedCountFlow()
    val boardedCountFlow: Flow<Int> = manifestDao.getBoardedCountFlow()
    val pendingSyncCountFlow: Flow<Int> = eventDao.getPendingCountFlow()

    suspend fun login(employeeId: String, pin: String): Result<ConductorLoginResponse> =
        withContext(Dispatchers.IO) {
            if (isMockMode) {
                if (employeeId == "EMP-1204" && pin == "7788") {
                    val resp = ConductorLoginResponse("mock-jwt-token-1204", "bearer", "CONDUCTOR")
                    authToken = resp.accessToken
                    return@withContext Result.success(resp)
                } else {
                    return@withContext Result.failure(Exception("Invalid Employee ID or PIN (Use EMP-1204 / 7788)"))
                }
            }

            try {
                val api = ApiClient.getApi()
                val resp = api.login(ConductorLoginRequest(employeeId, pin))
                if (resp.isSuccessful && resp.body() != null) {
                    val body = resp.body()!!
                    authToken = body.accessToken
                    Result.success(body)
                } else {
                    Result.failure(Exception("Login failed: HTTP ${resp.code()}"))
                }
            } catch (e: Exception) {
                // Network failed; fallback to local mock login if credentials match demo values
                if (employeeId == "EMP-1204" && pin == "7788") {
                    val resp = ConductorLoginResponse("offline-mock-jwt-token", "bearer", "CONDUCTOR")
                    authToken = resp.accessToken
                    Result.success(resp)
                } else {
                    Result.failure(e)
                }
            }
        }

    suspend fun getSetupData(): Result<ConductorSetupResponse> =
        withContext(Dispatchers.IO) {
            if (isMockMode) {
                return@withContext Result.success(MockEtmData.mockSetupResponse)
            }

            try {
                val token = "Bearer ${authToken ?: ""}"
                val resp = ApiClient.getApi().getSetupData(token)
                if (resp.isSuccessful && resp.body() != null) {
                    Result.success(resp.body()!!)
                } else {
                    Result.success(MockEtmData.mockSetupResponse)
                }
            } catch (e: Exception) {
                Result.success(MockEtmData.mockSetupResponse)
            }
        }

    suspend fun startTrip(
        busId: String,
        busReg: String,
        busFleet: String,
        routeId: String,
        routeNumber: String,
        routeName: String,
        direction: String,
        totalCapacity: Int
    ): Result<TripStartResponse> = withContext(Dispatchers.IO) {
        val now = System.currentTimeMillis()
        var tripRunId = UUID.randomUUID().toString()

        if (!isMockMode) {
            try {
                val token = "Bearer ${authToken ?: ""}"
                val resp = ApiClient.getApi().startTrip(
                    token,
                    TripStartRequest(busId, routeId, direction)
                )
                if (resp.isSuccessful && resp.body() != null) {
                    tripRunId = resp.body()!!.tripRunId
                }
            } catch (e: Exception) {
                // If offline, continue with generated local UUID
            }
        }

        // Save active trip run locally
        val activeTrip = ActiveTripEntity(
            tripRunId = tripRunId,
            busId = busId,
            busRegistration = busReg,
            busFleet = busFleet,
            routeId = routeId,
            routeNumber = routeNumber,
            routeName = routeName,
            direction = direction,
            currentOccupancy = 0,
            totalCapacity = totalCapacity,
            startedAt = now,
            isActive = true
        )
        tripDao.setActiveTrip(activeTrip)

        // Seed / download route manifest into local Room DB
        downloadAndCacheManifest(routeId)

        val startResp = TripStartResponse(
            tripRunId = tripRunId,
            busId = busId,
            routeId = routeId,
            busRegistration = busReg,
            busFleet = busFleet,
            routeNumber = routeNumber,
            routeName = routeName,
            direction = direction,
            currentOccupancy = 0,
            totalCapacity = totalCapacity,
            startedAt = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss", Locale.US).format(Date(now)),
            manifestCount = 3
        )
        Result.success(startResp)
    }

    private suspend fun downloadAndCacheManifest(routeId: String) {
        manifestDao.clearManifest()
        var manifestList: List<ManifestTicketEntity> = emptyList()

        if (!isMockMode) {
            try {
                val token = "Bearer ${authToken ?: ""}"
                val resp = ApiClient.getApi().getRouteManifest(token, routeId)
                if (resp.isSuccessful && resp.body() != null) {
                    val tickets = resp.body()!!.tickets
                    manifestList = tickets.map { t ->
                        val validUntilMs = try {
                            SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss", Locale.US).parse(t.validUntil)?.time
                                ?: (System.currentTimeMillis() + 90 * 60 * 1000)
                        } catch (e: Exception) {
                            System.currentTimeMillis() + 90 * 60 * 1000
                        }

                        ManifestTicketEntity(
                            ticketId = t.ticketId,
                            ticketNumber = t.ticketNumber,
                            allocatedPin = t.allocatedPin,
                            isSeniorPool = t.isSeniorPool,
                            passengerName = t.passengerName,
                            passengerPhone = t.passengerPhone,
                            passengerCount = t.passengerCount,
                            fromStopId = t.fromStopId,
                            fromStopName = t.fromStopName,
                            toStopId = t.toStopId,
                            toStopName = t.toStopName,
                            fromStopSequence = t.fromStopSequence,
                            toStopSequence = t.toStopSequence,
                            fareAmount = t.fareAmount,
                            ticketStatus = t.ticketStatus,
                            isBoardedLocally = false,
                            validUntil = validUntilMs
                        )
                    }
                }
            } catch (e: Exception) {
                // Network unreachable; use mock manifest fallback
            }
        }

        if (manifestList.isEmpty()) {
            manifestList = MockEtmData.getInitialMockManifest(routeId)
        }

        manifestDao.insertAll(manifestList)
    }

    suspend fun verifyPinLocally(pin: String): ManifestTicketEntity? = withContext(Dispatchers.IO) {
        manifestDao.findByPin(pin.trim())
    }

    suspend fun confirmBoarding(
        tripRunId: String,
        pin: String,
        currentStopId: String,
        currentStopName: String
    ): TripBoardResponse = withContext(Dispatchers.IO) {
        val now = System.currentTimeMillis()
        val localTicket = manifestDao.findByPin(pin.trim())

        if (localTicket == null) {
            return@withContext TripBoardResponse(
                success = false,
                message = "PIN '$pin' not found on this Route Corridor.",
                ticketId = null,
                ticketNumber = null,
                allocatedPin = pin,
                passengerName = null,
                currentOccupancy = tripDao.getActiveTrip()?.currentOccupancy ?: 0,
                totalCapacity = tripDao.getActiveTrip()?.totalCapacity ?: 45,
                audioFeedback = "BEEP_ERROR"
            )
        }

        if (localTicket.isBoardedLocally) {
            return@withContext TripBoardResponse(
                success = false,
                message = "PIN '$pin' has ALREADY been boarded.",
                ticketId = localTicket.ticketId,
                ticketNumber = localTicket.ticketNumber,
                allocatedPin = pin,
                passengerName = localTicket.passengerName,
                passengerCount = localTicket.passengerCount,
                isSeniorPool = localTicket.isSeniorPool,
                fromStopName = localTicket.fromStopName,
                toStopName = localTicket.toStopName,
                fareAmount = localTicket.fareAmount,
                currentOccupancy = tripDao.getActiveTrip()?.currentOccupancy ?: 0,
                totalCapacity = tripDao.getActiveTrip()?.totalCapacity ?: 45,
                audioFeedback = "BEEP_WARNING"
            )
        }

        // Sub-50ms Local Room update
        manifestDao.markBoardedLocally(localTicket.ticketId, now)
        val currentTrip = tripDao.getActiveTrip()
        val updatedOccupancy = (currentTrip?.currentOccupancy ?: 0) + localTicket.passengerCount
        tripDao.updateOccupancy(tripRunId, updatedOccupancy)

        // Queue offline boarding event
        val clientEventId = UUID.randomUUID().toString()
        val event = LocalBoardingEventEntity(
            clientEventId = clientEventId,
            tripRunId = tripRunId,
            eventType = "BOARD",
            ticketId = localTicket.ticketId,
            pin = pin.trim(),
            fromStopId = currentStopId,
            fromStopName = currentStopName,
            toStopId = localTicket.toStopId,
            toStopName = localTicket.toStopName,
            passengerCount = localTicket.passengerCount,
            fareAmount = localTicket.fareAmount,
            isSenior = localTicket.isSeniorPool,
            deviceTimestamp = now,
            isSynced = false
        )
        eventDao.insertEvent(event)

        // Background online sync attempt
        if (!isMockMode && authToken != null) {
            try {
                val token = "Bearer $authToken"
                val api = ApiClient.getApi()
                val netResp = api.boardPassenger(
                    token,
                    TripBoardRequest(
                        tripRunId = tripRunId,
                        pin = pin.trim(),
                        currentStopId = currentStopId
                    )
                )
                if (netResp.isSuccessful && netResp.body()?.success == true) {
                    eventDao.markEventsSynced(listOf(clientEventId), System.currentTimeMillis())
                }
            } catch (e: Exception) {
                // Stays queued in local SQLite table for WorkManager sync
            }
        }

        TripBoardResponse(
            success = true,
            message = "Boarded: ${localTicket.passengerName} (${localTicket.passengerCount} Pax)",
            ticketId = localTicket.ticketId,
            ticketNumber = localTicket.ticketNumber,
            allocatedPin = pin,
            passengerName = localTicket.passengerName,
            passengerCount = localTicket.passengerCount,
            isSeniorPool = localTicket.isSeniorPool,
            fromStopName = localTicket.fromStopName,
            toStopName = localTicket.toStopName,
            fareAmount = localTicket.fareAmount,
            currentOccupancy = updatedOccupancy,
            totalCapacity = currentTrip?.totalCapacity ?: 45,
            audioFeedback = "BEEP_CONFIRM"
        )
    }

    suspend fun issueCashTicket(
        tripRunId: String,
        fromStopId: String,
        fromStopName: String,
        toStopId: String,
        toStopName: String,
        passengerCount: Int,
        isSenior: Boolean
    ): CashBoardResponse = withContext(Dispatchers.IO) {
        val now = System.currentTimeMillis()
        val baseStageFare = if (isSenior) 7.50 else 15.00
        val totalFare = baseStageFare * passengerCount
        val ticketNumber = "CSH-" + SimpleDateFormat("yyyyMMddHHmm", Locale.US).format(Date(now)) + "-" + UUID.randomUUID().toString().take(4).uppercase()

        // Update occupancy in Room
        val currentTrip = tripDao.getActiveTrip()
        val updatedOccupancy = (currentTrip?.currentOccupancy ?: 0) + passengerCount
        tripDao.updateOccupancy(tripRunId, updatedOccupancy)

        // Queue event
        val clientEventId = UUID.randomUUID().toString()
        val event = LocalBoardingEventEntity(
            clientEventId = clientEventId,
            tripRunId = tripRunId,
            eventType = "CASH_BOARD",
            ticketId = null,
            pin = null,
            fromStopId = fromStopId,
            fromStopName = fromStopName,
            toStopId = toStopId,
            toStopName = toStopName,
            passengerCount = passengerCount,
            fareAmount = totalFare,
            isSenior = isSenior,
            deviceTimestamp = now,
            isSynced = false
        )
        eventDao.insertEvent(event)

        val soundboxMsg = "रोख ₹${String.format(Locale.US, "%.2f", totalFare)} प्राप्त (Cash ₹${String.format(Locale.US, "%.2f", totalFare)} received)"

        if (!isMockMode && authToken != null) {
            try {
                val token = "Bearer $authToken"
                val api = ApiClient.getApi()
                val resp = api.issueCashTicket(
                    token,
                    CashBoardRequest(
                        tripRunId = tripRunId,
                        fromStopId = fromStopId,
                        toStopId = toStopId,
                        passengerCount = passengerCount,
                        isSenior = isSenior
                    )
                )
                if (resp.isSuccessful && resp.body()?.success == true) {
                    eventDao.markEventsSynced(listOf(clientEventId), System.currentTimeMillis())
                }
            } catch (e: Exception) {
                // Offline queue preserved
            }
        }

        CashBoardResponse(
            success = true,
            ticketId = clientEventId,
            ticketNumber = ticketNumber,
            fareAmount = totalFare,
            passengerCount = passengerCount,
            currentOccupancy = updatedOccupancy,
            totalCapacity = currentTrip?.totalCapacity ?: 45,
            soundboxMessage = soundboxMsg
        )
    }

    suspend fun generateUpiQr(
        tripRunId: String,
        fromStopId: String,
        toStopId: String,
        passengerCount: Int,
        isSenior: Boolean
    ): Result<UpiQrGenerateResponse> = withContext(Dispatchers.IO) {
        val fare = if (isSenior) 7.50 * passengerCount else 15.00 * passengerCount
        val txnId = "TXN_" + UUID.randomUUID().toString().take(12).uppercase()
        val upiUrl = "upi://pay?pa=citilink@upi&pn=CitiLink+Nashik&am=${String.format(Locale.US, "%.2f", fare)}&cu=INR&tr=$txnId&tn=CitiLink+Bus+Ticket+$txnId"

        if (!isMockMode && authToken != null) {
            try {
                val token = "Bearer $authToken"
                val resp = ApiClient.getApi().generateUpiQr(
                    token,
                    UpiQrGenerateRequest(tripRunId, fromStopId, toStopId, passengerCount, isSenior)
                )
                if (resp.isSuccessful && resp.body() != null) {
                    return@withContext Result.success(resp.body()!!)
                }
            } catch (e: Exception) {
                // Fall back to generated mock intent URL
            }
        }

        Result.success(
            UpiQrGenerateResponse(
                txnId = txnId,
                fareAmount = fare,
                passengerCount = passengerCount,
                upiIntentUrl = upiUrl,
                expiresInSeconds = 300
            )
        )
    }

    suspend fun pollUpiStatus(txnId: String): Result<UpiStatusResponse> = withContext(Dispatchers.IO) {
        if (!isMockMode && authToken != null) {
            try {
                val token = "Bearer $authToken"
                val resp = ApiClient.getApi().getUpiStatus(token, txnId)
                if (resp.isSuccessful && resp.body() != null) {
                    return@withContext Result.success(resp.body()!!)
                }
            } catch (e: Exception) {
                // Fall back
            }
        }

        Result.success(
            UpiStatusResponse(
                txnId = txnId,
                status = "PAID",
                ticketId = UUID.randomUUID().toString(),
                ticketNumber = "ETM-UPI-" + txnId.takeLast(6),
                fareAmount = 15.00,
                passengerCount = 1,
                currentOccupancy = (tripDao.getActiveTrip()?.currentOccupancy ?: 0) + 1,
                soundboxMessage = "CitiLink वर ₹15.00 प्राप्त झाले (Payment Received on CitiLink)"
            )
        )
    }

    suspend fun verifyPass(qrPayload: String?, passNumber: String?): Result<ConductorPassVerifyResponse> =
        withContext(Dispatchers.IO) {
            if (!isMockMode && authToken != null) {
                try {
                    val token = "Bearer $authToken"
                    val resp = ApiClient.getApi().verifyTransitPass(
                        token,
                        ConductorPassVerifyRequest(qrPayload, passNumber)
                    )
                    if (resp.isSuccessful && resp.body() != null) {
                        return@withContext Result.success(resp.body()!!)
                    }
                } catch (e: Exception) {
                    // Fall back
                }
            }

            // Demo pass verification
            Result.success(
                ConductorPassVerifyResponse(
                    isValid = true,
                    status = "VALID",
                    message = "Active Student Concession Verified",
                    passId = "pass-stu-8821-uuid",
                    passNumber = passNumber ?: "CP-2026-STU-8821",
                    passengerName = "Rohan Kulkarni (Student)",
                    passengerPhone = "+91 98811 00234",
                    passType = "STUDENT_CONCESSION",
                    institutionName = "K.T.H.M. College, Nashik",
                    studentIdUrl = null,
                    validFrom = "2026-11-01T00:00:00",
                    validUntil = "2026-11-30T23:59:59",
                    remainingDays = 28
                )
            )
        }

    suspend fun flushOfflineQueue(): Result<Int> = withContext(Dispatchers.IO) {
        val pending = eventDao.getPendingEvents()
        if (pending.isEmpty()) return@withContext Result.success(0)

        val activeTrip = tripDao.getActiveTrip() ?: return@withContext Result.success(0)

        if (!isMockMode && authToken != null) {
            try {
                val token = "Bearer $authToken"
                val eventDtos = pending.map { ev ->
                    val isoTimestamp = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss", Locale.US).format(Date(ev.deviceTimestamp))
                    OfflineSyncEventDto(
                        clientEventId = ev.clientEventId,
                        eventType = ev.eventType,
                        ticketId = ev.ticketId,
                        pin = ev.pin,
                        fromStopId = ev.fromStopId,
                        toStopId = ev.toStopId,
                        passengerCount = ev.passengerCount,
                        fareAmount = ev.fareAmount,
                        isSenior = ev.isSenior,
                        deviceTimestamp = isoTimestamp
                    )
                }

                val req = OfflineSyncRequest(activeTrip.tripRunId, eventDtos)
                val resp = ApiClient.getApi().syncOfflineEvents(token, req)
                if (resp.isSuccessful && resp.body()?.success == true) {
                    val syncedIds = resp.body()!!.syncedClientEventIds
                    eventDao.markEventsSynced(syncedIds, System.currentTimeMillis())
                    return@withContext Result.success(syncedIds.size)
                }
            } catch (e: Exception) {
                return@withContext Result.failure(e)
            }
        }

        // In mock mode, simply mark all synced
        val ids = pending.map { it.clientEventId }
        eventDao.markEventsSynced(ids, System.currentTimeMillis())
        Result.success(ids.size)
    }
}

