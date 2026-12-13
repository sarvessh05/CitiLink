package com.citilink.etm.data.repository

import com.citilink.etm.data.local.entities.ManifestTicketEntity
import com.citilink.etm.data.remote.BusDto
import com.citilink.etm.data.remote.ConductorSetupResponse
import com.citilink.etm.data.remote.RouteDto
import com.citilink.etm.data.remote.StopBriefDto
import java.util.UUID

object MockEtmData {

    val mockBuses = listOf(
        BusDto(
            id = "bus-101-uuid",
            registrationNumber = "MH-15-GV-0101",
            fleetNumber = "Bus #101",
            isElectric = true,
            seatedCapacity = 30,
            standingCapacity = 15,
            totalCapacity = 45
        ),
        BusDto(
            id = "bus-102-uuid",
            registrationNumber = "MH-15-GV-0102",
            fleetNumber = "Bus #102",
            isElectric = true,
            seatedCapacity = 30,
            standingCapacity = 15,
            totalCapacity = 45
        ),
        BusDto(
            id = "bus-103-uuid",
            registrationNumber = "MH-15-DX-0103",
            fleetNumber = "Bus #103",
            isElectric = false,
            seatedCapacity = 40,
            standingCapacity = 20,
            totalCapacity = 60
        )
    )

    val route12Stops = listOf(
        StopBriefDto("stop-1-cbs", "CBS Central Bus Stand", "CBS_01", 1, 0.0),
        StopBriefDto("stop-2-ashok", "Ashok Stambh", "ASH_02", 2, 1.2),
        StopBriefDto("stop-3-ravivar", "Ravivar Karanja", "RVK_03", 3, 2.4),
        StopBriefDto("stop-4-panchavati", "Panchavati Karanja", "PCV_04", 4, 3.8),
        StopBriefDto("stop-5-nimani", "Nimani Bus Station", "NIM_05", 5, 5.0)
    )

    val route166Stops = listOf(
        StopBriefDto("stop-1-cbs", "CBS Central Bus Stand", "CBS_01", 1, 0.0),
        StopBriefDto("stop-trimbak-1", "Mahatma Nagar", "MTN_02", 2, 4.0),
        StopBriefDto("stop-trimbak-2", "Satpur MIDC", "STP_03", 3, 8.5),
        StopBriefDto("stop-trimbak-3", "Trimbakeshwar Temple", "TRM_04", 4, 28.0)
    )

    val mockRoutes = listOf(
        RouteDto(
            id = "route-12-uuid",
            routeNumber = "Route 12",
            name = "CBS ➔ Panchavati ➔ Nimani",
            corridorCode = "CORRIDOR_12",
            direction = "UP",
            baseFare = 10.0,
            farePerKm = 2.5,
            stops = route12Stops
        ),
        RouteDto(
            id = "route-166-uuid",
            routeNumber = "Route 166",
            name = "CBS ➔ Trimbakeshwar Jyotirlinga",
            corridorCode = "CORRIDOR_166",
            direction = "UP",
            baseFare = 15.0,
            farePerKm = 3.0,
            stops = route166Stops
        )
    )

    val mockSetupResponse = ConductorSetupResponse(
        conductorName = "Kisanrao Patil",
        employeeId = "EMP-1204",
        depotName = "Nashik Central CBS Depot",
        buses = mockBuses,
        routes = mockRoutes
    )

    fun getInitialMockManifest(routeId: String): List<ManifestTicketEntity> {
        val now = System.currentTimeMillis()
        val validity90m = now + (90 * 60 * 1000)

        return listOf(
            ManifestTicketEntity(
                ticketId = "tkt-142-uuid",
                ticketNumber = "TK-20261102-142",
                allocatedPin = "142",
                isSeniorPool = false,
                passengerName = "Rahul Sharma",
                passengerPhone = "+91 98234 56789",
                passengerCount = 1,
                fromStopId = "stop-1-cbs",
                fromStopName = "CBS Central Bus Stand",
                toStopId = "stop-4-panchavati",
                toStopName = "Panchavati Karanja",
                fromStopSequence = 1,
                toStopSequence = 4,
                fareAmount = 15.00,
                ticketStatus = "PAID",
                isBoardedLocally = false,
                validUntil = validity90m
            ),
            ManifestTicketEntity(
                ticketId = "tkt-42-uuid",
                ticketNumber = "TK-20261102-042",
                allocatedPin = "42",
                isSeniorPool = true,
                passengerName = "Sunita Deshmukh (Senior 60+)",
                passengerPhone = "+91 94222 11002",
                passengerCount = 1,
                fromStopId = "stop-1-cbs",
                fromStopName = "CBS Central Bus Stand",
                toStopId = "stop-4-panchavati",
                toStopName = "Panchavati Karanja",
                fromStopSequence = 1,
                toStopSequence = 4,
                fareAmount = 7.50,
                ticketStatus = "PAID",
                isBoardedLocally = false,
                validUntil = validity90m
            ),
            ManifestTicketEntity(
                ticketId = "tkt-305-uuid",
                ticketNumber = "TK-20261102-305",
                allocatedPin = "305",
                isSeniorPool = false,
                passengerName = "Amit Patil & Friends",
                passengerPhone = "+91 98900 44321",
                passengerCount = 3,
                fromStopId = "stop-2-ashok",
                fromStopName = "Ashok Stambh",
                toStopId = "stop-5-nimani",
                toStopName = "Nimani Bus Station",
                fromStopSequence = 2,
                toStopSequence = 5,
                fareAmount = 36.00,
                ticketStatus = "PAID",
                isBoardedLocally = false,
                validUntil = validity90m
            )
        )
    }
}
