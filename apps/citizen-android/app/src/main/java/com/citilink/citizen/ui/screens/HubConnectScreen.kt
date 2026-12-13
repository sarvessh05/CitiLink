package com.citilink.citizen.ui.screens

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.slideInVertically
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.automirrored.rounded.ArrowForward
import androidx.compose.material.icons.rounded.AccessTime
import androidx.compose.material.icons.rounded.CheckCircle
import androidx.compose.material.icons.rounded.DirectionsBus
import androidx.compose.material.icons.rounded.FlightTakeoff
import androidx.compose.material.icons.rounded.LocationOn
import androidx.compose.material.icons.rounded.NearMe
import androidx.compose.material.icons.rounded.SwapVert
import androidx.compose.material.icons.rounded.Train
import androidx.compose.material.icons.rounded.WarningAmber
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.citilink.citizen.ui.components.BentoCard
import com.citilink.citizen.ui.theme.AlertRed
import com.citilink.citizen.ui.theme.OutlineLight
import com.citilink.citizen.ui.theme.PrimaryLight
import com.citilink.citizen.ui.theme.SecondaryContainerBlue
import com.citilink.citizen.ui.theme.SecondaryTransitBlue
import com.citilink.citizen.ui.theme.SuccessGreen
import com.citilink.citizen.ui.theme.SurfaceContainerHighLight
import com.citilink.citizen.ui.theme.SurfaceContainerLowLight
import com.citilink.citizen.ui.theme.SurfaceContainerLowestLight
import com.citilink.citizen.ui.theme.SurfaceLight
import com.citilink.citizen.ui.theme.WarningAmber

enum class IntermodalHubType {
    RAILWAY_STATION,
    OZAR_AIRPORT
}

enum class TravelDirection {
    CATCHING_DEPARTURE,
    ARRIVED_IN_NASHIK
}

data class TrainFlightPreset(
    val name: String,
    val codeOrNumber: String,
    val scheduledTime: String,
    val hubType: IntermodalHubType
)

val POPULAR_NASHIK_SERVICES = listOf(
    TrainFlightPreset("Panchavati Exp", "12110 • CSMT", "06:10 AM", IntermodalHubType.RAILWAY_STATION),
    TrainFlightPreset("Vande Bharat", "20706 • CSMT", "08:50 AM", IntermodalHubType.RAILWAY_STATION),
    TrainFlightPreset("Tapovan Exp", "17618 • Mumbai", "05:40 PM", IntermodalHubType.RAILWAY_STATION),
    TrainFlightPreset("Godavari Exp", "12118 • LTT", "03:00 PM", IntermodalHubType.RAILWAY_STATION),
    TrainFlightPreset("IndiGo / SpiceJet", "6E-7201 • DEL/HYD", "11:30 AM", IntermodalHubType.OZAR_AIRPORT),
    TrainFlightPreset("Star Air", "S9-102 • BLR", "04:15 PM", IntermodalHubType.OZAR_AIRPORT)
)

val NASHIK_ORIGINS = listOf(
    "City Centre Mall (CCM)",
    "Gangapur Road (BYK Circle)",
    "College Road (Model Colony)",
    "Satpur Colony (MIDC)",
    "Indira Nagar (Jogging Track)",
    "CBS West Terminal",
    "Panchavati Karanja",
    "Pathardi Phata"
)

fun calculateBackwardDeparture(timeStr: String, minutesBefore: Int): String {
    try {
        val parts = timeStr.trim().split(" ")
        val timeParts = parts[0].split(":")
        var hour = timeParts[0].toInt()
        val min = timeParts[1].toInt()
        val isPm = parts.getOrNull(1)?.uppercase() == "PM"
        if (isPm && hour < 12) hour += 12
        if (!isPm && hour == 12) hour = 0

        var totalMinutes = (hour * 60 + min) - minutesBefore
        if (totalMinutes < 0) totalMinutes += 24 * 60

        val newHour24 = (totalMinutes / 60) % 24
        val newMin = totalMinutes % 60
        val newIsPm = newHour24 >= 12
        val newHour12 = when {
            newHour24 == 0 -> 12
            newHour24 > 12 -> newHour24 - 12
            else -> newHour24
        }
        return String.format("%02d:%02d %s", newHour12, newMin, if (newIsPm) "PM" else "AM")
    } catch (e: Exception) {
        return "04:30 PM"
    }
}

@Composable
fun HubConnectScreen(
    onBackClick: () -> Unit,
    onBookConnectionClick: (fromStop: String, toStop: String, fare: Int) -> Unit = { _, _, _ -> }
) {
    var selectedHub by remember { mutableStateOf(IntermodalHubType.RAILWAY_STATION) }
    var travelDirection by remember { mutableStateOf(TravelDirection.CATCHING_DEPARTURE) }
    var selectedOrigin by remember { mutableStateOf("City Centre Mall (CCM)") }
    var selectedService by remember { mutableStateOf(POPULAR_NASHIK_SERVICES[0]) }
    var bufferMinutes by remember { mutableStateOf(45) }
    var preferDirectRoute by remember { mutableStateOf(false) }

    val isDirectAvailable = selectedOrigin.contains("CBS") || selectedOrigin.contains("Panchavati")
    val dwarkaCushionMinutes = 12

    // Transit Duration Calculations
    val transitDurationMinutes = if (isDirectAvailable || preferDirectRoute) {
        26 + dwarkaCushionMinutes
    } else {
        16 + 6 + 26 + dwarkaCushionMinutes // Feeder (16m) + Transfer (6m) + Mainline (26m) + Dwarka (12m) = 60m
    }

    val totalMinutesBeforeDeparture = bufferMinutes + transitDurationMinutes
    val calculatedDepartureTime = remember(selectedService.scheduledTime, totalMinutesBeforeDeparture) {
        calculateBackwardDeparture(selectedService.scheduledTime, totalMinutesBeforeDeparture)
    }

    val estimatedFare = if (isDirectAvailable || preferDirectRoute) 15 else 25

    Surface(
        modifier = Modifier.fillMaxSize(),
        color = SurfaceLight
    ) {
        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(bottom = 90.dp)
        ) {
            // Top App Bar
            item {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp, vertical = 12.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    IconButton(
                        onClick = onBackClick,
                        modifier = Modifier
                            .size(38.dp)
                            .clip(CircleShape)
                            .background(SurfaceContainerLowLight)
                    ) {
                        Icon(
                            imageVector = Icons.AutoMirrored.Rounded.ArrowBack,
                            contentDescription = "Back",
                            tint = PrimaryLight
                        )
                    }

                    Spacer(modifier = Modifier.width(12.dp))

                    Column {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text(
                                text = "HubConnect",
                                fontSize = 18.sp,
                                fontWeight = FontWeight.ExtraBold,
                                color = PrimaryLight
                            )
                            Spacer(modifier = Modifier.width(6.dp))
                            Box(
                                modifier = Modifier
                                    .clip(RoundedCornerShape(4.dp))
                                    .background(SecondaryContainerBlue)
                                    .padding(horizontal = 6.dp, vertical = 2.dp)
                            ) {
                                Text(
                                    text = "V1 PREVIEW",
                                    fontSize = 9.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = Color.White
                                )
                            }
                        }
                        Text(
                            text = "Station & Airport Transit Assistant",
                            fontSize = 12.sp,
                            color = OutlineLight
                        )
                    }
                }
            }

            // 1. Hub Type Selector (Railway Station vs Ozar Airport)
            item {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp, vertical = 6.dp),
                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    // Nashik Road Station Card
                    Card(
                        modifier = Modifier
                            .weight(1f)
                            .clickable {
                                selectedHub = IntermodalHubType.RAILWAY_STATION
                                selectedService = POPULAR_NASHIK_SERVICES[0]
                                bufferMinutes = 45
                            },
                        shape = RoundedCornerShape(16.dp),
                        colors = CardDefaults.cardColors(
                            containerColor = if (selectedHub == IntermodalHubType.RAILWAY_STATION)
                                SecondaryTransitBlue else SurfaceContainerLowestLight
                        ),
                        elevation = CardDefaults.cardElevation(defaultElevation = 2.dp)
                    ) {
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(12.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Icon(
                                imageVector = Icons.Rounded.Train,
                                contentDescription = null,
                                tint = if (selectedHub == IntermodalHubType.RAILWAY_STATION) Color.White else SecondaryTransitBlue,
                                modifier = Modifier.size(24.dp)
                            )
                            Spacer(modifier = Modifier.width(8.dp))
                            Column {
                                Text(
                                    text = "Nashik Road",
                                    fontSize = 13.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = if (selectedHub == IntermodalHubType.RAILWAY_STATION) Color.White else PrimaryLight
                                )
                                Text(
                                    text = "Railway Hub",
                                    fontSize = 10.sp,
                                    color = if (selectedHub == IntermodalHubType.RAILWAY_STATION) Color.White.copy(alpha = 0.8f) else OutlineLight
                                )
                            }
                        }
                    }

                    // Ozar Airport Card
                    Card(
                        modifier = Modifier
                            .weight(1f)
                            .clickable {
                                selectedHub = IntermodalHubType.OZAR_AIRPORT
                                selectedService = POPULAR_NASHIK_SERVICES[4]
                                bufferMinutes = 90
                            },
                        shape = RoundedCornerShape(16.dp),
                        colors = CardDefaults.cardColors(
                            containerColor = if (selectedHub == IntermodalHubType.OZAR_AIRPORT)
                                SecondaryTransitBlue else SurfaceContainerLowestLight
                        ),
                        elevation = CardDefaults.cardElevation(defaultElevation = 2.dp)
                    ) {
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(12.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Icon(
                                imageVector = Icons.Rounded.FlightTakeoff,
                                contentDescription = null,
                                tint = if (selectedHub == IntermodalHubType.OZAR_AIRPORT) Color.White else SecondaryTransitBlue,
                                modifier = Modifier.size(24.dp)
                            )
                            Spacer(modifier = Modifier.width(8.dp))
                            Column {
                                Text(
                                    text = "Ozar Airport",
                                    fontSize = 13.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = if (selectedHub == IntermodalHubType.OZAR_AIRPORT) Color.White else PrimaryLight
                                )
                                Text(
                                    text = "ISK Terminal",
                                    fontSize = 10.sp,
                                    color = if (selectedHub == IntermodalHubType.OZAR_AIRPORT) Color.White.copy(alpha = 0.8f) else OutlineLight
                                )
                            }
                        }
                    }
                }
            }

            // 2. Journey Direction Switcher
            item {
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp, vertical = 6.dp)
                        .clip(RoundedCornerShape(12.dp))
                        .background(SurfaceContainerLowLight)
                        .padding(4.dp)
                ) {
                    Row(modifier = Modifier.fillMaxWidth()) {
                        Box(
                            modifier = Modifier
                                .weight(1f)
                                .clip(RoundedCornerShape(10.dp))
                                .background(
                                    if (travelDirection == TravelDirection.CATCHING_DEPARTURE)
                                        SurfaceContainerLowestLight else Color.Transparent
                                )
                                .clickable { travelDirection = TravelDirection.CATCHING_DEPARTURE }
                                .padding(vertical = 8.dp),
                            contentAlignment = Alignment.Center
                        ) {
                            Text(
                                text = "Catch Departure 🚆",
                                fontSize = 12.sp,
                                fontWeight = if (travelDirection == TravelDirection.CATCHING_DEPARTURE) FontWeight.Bold else FontWeight.Medium,
                                color = PrimaryLight
                            )
                        }

                        Box(
                            modifier = Modifier
                                .weight(1f)
                                .clip(RoundedCornerShape(10.dp))
                                .background(
                                    if (travelDirection == TravelDirection.ARRIVED_IN_NASHIK)
                                        SurfaceContainerLowestLight else Color.Transparent
                                )
                                .clickable { travelDirection = TravelDirection.ARRIVED_IN_NASHIK }
                                .padding(vertical = 8.dp),
                            contentAlignment = Alignment.Center
                        ) {
                            Text(
                                text = "Arrived in Nashik 🏠",
                                fontSize = 12.sp,
                                fontWeight = if (travelDirection == TravelDirection.ARRIVED_IN_NASHIK) FontWeight.Bold else FontWeight.Medium,
                                color = PrimaryLight
                            )
                        }
                    }
                }
            }

            // 3. Journey Origin & Destination Selector
            item {
                BentoCard(
                    modifier = Modifier.padding(horizontal = 16.dp, vertical = 6.dp),
                    backgroundColor = SurfaceContainerLowestLight
                ) {
                    Column(modifier = Modifier.fillMaxWidth()) {
                        Text(
                            text = if (travelDirection == TravelDirection.CATCHING_DEPARTURE) "TRIP ORIGIN & DESTINATION" else "DESTINATION IN NASHIK",
                            fontSize = 11.sp,
                            fontWeight = FontWeight.Bold,
                            color = OutlineLight,
                            letterSpacing = 0.5.sp
                        )

                        Spacer(modifier = Modifier.height(10.dp))

                        // Origin Location
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Icon(
                                imageVector = Icons.Rounded.NearMe,
                                contentDescription = null,
                                tint = SecondaryTransitBlue,
                                modifier = Modifier.size(18.dp)
                            )
                            Spacer(modifier = Modifier.width(8.dp))
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    text = if (travelDirection == TravelDirection.CATCHING_DEPARTURE) "Starting Point (Your Location)" else "Arrival Hub",
                                    fontSize = 10.sp,
                                    color = OutlineLight
                                )
                                Text(
                                    text = if (travelDirection == TravelDirection.CATCHING_DEPARTURE) selectedOrigin else if (selectedHub == IntermodalHubType.RAILWAY_STATION) "Nashik Road Railway Station" else "Ozar Airport (ISK)",
                                    fontSize = 14.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = PrimaryLight
                                )
                            }
                        }

                        // Quick origin chips
                        if (travelDirection == TravelDirection.CATCHING_DEPARTURE) {
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .padding(top = 8.dp)
                                    .horizontalScroll(rememberScrollState()),
                                horizontalArrangement = Arrangement.spacedBy(6.dp)
                            ) {
                                NASHIK_ORIGINS.forEach { origin ->
                                    val isSelected = origin == selectedOrigin
                                    Box(
                                        modifier = Modifier
                                            .clip(RoundedCornerShape(999.dp))
                                            .background(if (isSelected) SecondaryContainerBlue else SurfaceContainerLowLight)
                                            .clickable { selectedOrigin = origin }
                                            .padding(horizontal = 10.dp, vertical = 5.dp)
                                    ) {
                                        Text(
                                            text = origin.substringBefore(" ("),
                                            fontSize = 11.sp,
                                            fontWeight = FontWeight.SemiBold,
                                            color = if (isSelected) Color.White else PrimaryLight
                                        )
                                    }
                                }
                            }
                        }

                        Spacer(modifier = Modifier.height(12.dp))

                        // Destination Location
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Icon(
                                imageVector = Icons.Rounded.LocationOn,
                                contentDescription = null,
                                tint = AlertRed,
                                modifier = Modifier.size(18.dp)
                            )
                            Spacer(modifier = Modifier.width(8.dp))
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    text = if (travelDirection == TravelDirection.CATCHING_DEPARTURE) "Destination Hub" else "Heading To",
                                    fontSize = 10.sp,
                                    color = OutlineLight
                                )
                                Text(
                                    text = if (travelDirection == TravelDirection.CATCHING_DEPARTURE) {
                                        if (selectedHub == IntermodalHubType.RAILWAY_STATION) "Nashik Road Railway Station (Stand 1)" else "Ozar HAL / Airport Terminal"
                                    } else selectedOrigin,
                                    fontSize = 14.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = PrimaryLight
                                )
                            }
                        }
                    }
                }
            }

            // 4. Popular Service / Train Time Selector
            item {
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 16.dp, vertical = 6.dp)
                ) {
                    Text(
                        text = if (selectedHub == IntermodalHubType.RAILWAY_STATION) "SELECT TRAIN OR DEPARTURE TIME" else "SELECT FLIGHT OR TIMING",
                        fontSize = 11.sp,
                        fontWeight = FontWeight.Bold,
                        color = OutlineLight,
                        letterSpacing = 0.5.sp
                    )

                    Spacer(modifier = Modifier.height(8.dp))

                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .horizontalScroll(rememberScrollState()),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        POPULAR_NASHIK_SERVICES
                            .filter { it.hubType == selectedHub }
                            .forEach { service ->
                                val isSelected = service.name == selectedService.name
                                Card(
                                    modifier = Modifier
                                        .clickable { selectedService = service },
                                    shape = RoundedCornerShape(12.dp),
                                    colors = CardDefaults.cardColors(
                                        containerColor = if (isSelected) SurfaceContainerHighLight else SurfaceContainerLowestLight
                                    ),
                                    border = if (isSelected) androidx.compose.foundation.BorderStroke(1.5.dp, SecondaryTransitBlue) else null
                                ) {
                                    Column(modifier = Modifier.padding(horizontal = 12.dp, vertical = 8.dp)) {
                                        Text(
                                            text = service.name,
                                            fontSize = 12.sp,
                                            fontWeight = FontWeight.Bold,
                                            color = PrimaryLight
                                        )
                                        Text(
                                            text = "${service.scheduledTime} • ${service.codeOrNumber}",
                                            fontSize = 10.sp,
                                            color = SecondaryTransitBlue,
                                            fontWeight = FontWeight.SemiBold
                                        )
                                    }
                                }
                            }
                    }
                }
            }

            // 5. Buffer Cushion Selector
            item {
                BentoCard(
                    modifier = Modifier.padding(horizontal = 16.dp, vertical = 6.dp),
                    backgroundColor = SurfaceContainerLowestLight
                ) {
                    Column(modifier = Modifier.fillMaxWidth()) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Icon(
                                    imageVector = Icons.Rounded.AccessTime,
                                    contentDescription = null,
                                    tint = WarningAmber,
                                    modifier = Modifier.size(16.dp)
                                )
                                Spacer(modifier = Modifier.width(6.dp))
                                Text(
                                    text = "Safe Arrival Buffer",
                                    fontSize = 12.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = PrimaryLight
                                )
                            }

                            Text(
                                text = "Reach ${bufferMinutes}m prior",
                                fontSize = 11.sp,
                                fontWeight = FontWeight.ExtraBold,
                                color = SecondaryTransitBlue
                            )
                        }

                        Spacer(modifier = Modifier.height(10.dp))

                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            val bufferOptions = if (selectedHub == IntermodalHubType.RAILWAY_STATION)
                                listOf(30, 45, 60) else listOf(60, 90, 120)

                            bufferOptions.forEach { minutes ->
                                val isSelected = bufferMinutes == minutes
                                Box(
                                    modifier = Modifier
                                        .weight(1f)
                                        .clip(RoundedCornerShape(8.dp))
                                        .background(if (isSelected) SecondaryTransitBlue else SurfaceContainerLowLight)
                                        .clickable { bufferMinutes = minutes }
                                        .padding(vertical = 8.dp),
                                    contentAlignment = Alignment.Center
                                ) {
                                    Text(
                                        text = if (minutes >= 60) "${minutes / 60} hr before" else "$minutes min before",
                                        fontSize = 11.sp,
                                        fontWeight = FontWeight.Bold,
                                        color = if (isSelected) Color.White else PrimaryLight
                                    )
                                }
                            }
                        }
                    }
                }
            }

            // 6. Recommended Safe Transit Plan (The Solution Card)
            item {
                AnimatedVisibility(
                    visible = true,
                    enter = fadeIn(tween(400)) + slideInVertically(tween(400))
                ) {
                    BentoCard(
                        modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp),
                        backgroundColor = SurfaceContainerLowestLight
                    ) {
                        Column(modifier = Modifier.fillMaxWidth()) {
                            // Safe Departure Hero Callout
                            Box(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clip(RoundedCornerShape(12.dp))
                                    .background(
                                        Brush.horizontalGradient(
                                            listOf(
                                                SecondaryTransitBlue,
                                                SecondaryContainerBlue
                                            )
                                        )
                                    )
                                    .padding(14.dp)
                            ) {
                                Column {
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        horizontalArrangement = Arrangement.SpaceBetween,
                                        verticalAlignment = Alignment.CenterVertically
                                    ) {
                                        Text(
                                            text = "RECOMMENDED DEPARTURE",
                                            fontSize = 10.sp,
                                            fontWeight = FontWeight.Bold,
                                            color = Color.White.copy(alpha = 0.85f),
                                            letterSpacing = 0.5.sp
                                        )
                                        Box(
                                            modifier = Modifier
                                                .clip(RoundedCornerShape(999.dp))
                                                .background(SuccessGreen)
                                                .padding(horizontal = 8.dp, vertical = 2.dp)
                                        ) {
                                            Text(
                                                text = "🟢 $bufferMinutes Min Safe Buffer",
                                                fontSize = 9.sp,
                                                fontWeight = FontWeight.Bold,
                                                color = Color.White
                                            )
                                        }
                                    }

                                    Spacer(modifier = Modifier.height(4.dp))

                                    Text(
                                        text = "Leave ${selectedOrigin.substringBefore(" (")} by $calculatedDepartureTime",
                                        fontSize = 18.sp,
                                        fontWeight = FontWeight.ExtraBold,
                                        color = Color.White
                                    )

                                    Text(
                                        text = "Catches ${selectedService.name} (${selectedService.scheduledTime}) with $bufferMinutes min safety cushion",
                                        fontSize = 11.sp,
                                        color = Color.White.copy(alpha = 0.9f)
                                    )
                                }
                            }

                            Spacer(modifier = Modifier.height(14.dp))

                            // Route Type Selector (Direct vs 1-Transfer)
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.spacedBy(8.dp)
                            ) {
                                Box(
                                    modifier = Modifier
                                        .weight(1f)
                                        .clip(RoundedCornerShape(8.dp))
                                        .background(if (!preferDirectRoute) SecondaryTransitBlue else SurfaceContainerLowLight)
                                        .clickable { preferDirectRoute = false }
                                        .padding(vertical = 8.dp),
                                    contentAlignment = Alignment.Center
                                ) {
                                    Text(
                                        text = "1-Transfer Route (₹25)",
                                        fontSize = 11.sp,
                                        fontWeight = FontWeight.Bold,
                                        color = if (!preferDirectRoute) Color.White else PrimaryLight
                                    )
                                }

                                Box(
                                    modifier = Modifier
                                        .weight(1f)
                                        .clip(RoundedCornerShape(8.dp))
                                        .background(if (preferDirectRoute) SecondaryTransitBlue else SurfaceContainerLowLight)
                                        .clickable { preferDirectRoute = true }
                                        .padding(vertical = 8.dp),
                                    contentAlignment = Alignment.Center
                                ) {
                                    Text(
                                        text = "Direct Bus (₹15)",
                                        fontSize = 11.sp,
                                        fontWeight = FontWeight.Bold,
                                        color = if (preferDirectRoute) Color.White else PrimaryLight
                                    )
                                }
                            }

                            Spacer(modifier = Modifier.height(14.dp))

                            // Step-by-Step Multi-Leg Route Breakdown
                            Text(
                                text = if (preferDirectRoute) "DIRECT ROUTE ITINERARY" else "TRANSIT ITINERARY & CONNECTIONS",
                                fontSize = 11.sp,
                                fontWeight = FontWeight.Bold,
                                color = OutlineLight,
                                letterSpacing = 0.5.sp
                            )

                            Spacer(modifier = Modifier.height(10.dp))

                            // Leg 1
                            Row(modifier = Modifier.fillMaxWidth()) {
                                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                    Box(
                                        modifier = Modifier
                                            .size(24.dp)
                                            .clip(CircleShape)
                                            .background(SecondaryTransitBlue),
                                        contentAlignment = Alignment.Center
                                    ) {
                                        Icon(
                                            imageVector = Icons.Rounded.DirectionsBus,
                                            contentDescription = null,
                                            tint = Color.White,
                                            modifier = Modifier.size(14.dp)
                                        )
                                    }
                                    Box(
                                        modifier = Modifier
                                            .width(2.dp)
                                            .height(36.dp)
                                            .background(SecondaryTransitBlue)
                                    )
                                }
                                Spacer(modifier = Modifier.width(10.dp))
                                Column {
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        horizontalArrangement = Arrangement.SpaceBetween
                                    ) {
                                        Text(
                                            text = "Board Route 104 (CCM ➔ CBS)",
                                            fontSize = 13.sp,
                                            fontWeight = FontWeight.Bold,
                                            color = PrimaryLight
                                        )
                                        Text(
                                            text = "05:08 PM",
                                            fontSize = 12.sp,
                                            fontWeight = FontWeight.SemiBold,
                                            color = SecondaryTransitBlue
                                        )
                                    }
                                    Text(
                                        text = "Board at CCM Corner Stand • Fare ₹10",
                                        fontSize = 11.sp,
                                        color = OutlineLight
                                    )
                                }
                            }

                            // Transfer Point
                            Row(modifier = Modifier.fillMaxWidth()) {
                                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                    Box(
                                        modifier = Modifier
                                            .size(24.dp)
                                            .clip(CircleShape)
                                            .background(SurfaceContainerHighLight),
                                        contentAlignment = Alignment.Center
                                    ) {
                                        Icon(
                                            imageVector = Icons.Rounded.SwapVert,
                                            contentDescription = null,
                                            tint = PrimaryLight,
                                            modifier = Modifier.size(14.dp)
                                        )
                                    }
                                    Box(
                                        modifier = Modifier
                                            .width(2.dp)
                                            .height(36.dp)
                                            .background(SecondaryTransitBlue)
                                    )
                                }
                                Spacer(modifier = Modifier.width(10.dp))
                                Column {
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        horizontalArrangement = Arrangement.SpaceBetween
                                    ) {
                                        Text(
                                            text = "Transfer at CBS Stand 3",
                                            fontSize = 12.sp,
                                            fontWeight = FontWeight.SemiBold,
                                            color = PrimaryLight
                                        )
                                        Text(
                                            text = "6 min transfer",
                                            fontSize = 11.sp,
                                            fontWeight = FontWeight.Medium,
                                            color = OutlineLight
                                        )
                                    }
                                    Text(
                                        text = "Arrive 05:22 PM • Walk to Bay 1 for Station direct line",
                                        fontSize = 11.sp,
                                        color = OutlineLight
                                    )
                                }
                            }

                            // Leg 2
                            Row(modifier = Modifier.fillMaxWidth()) {
                                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                    Box(
                                        modifier = Modifier
                                            .size(24.dp)
                                            .clip(CircleShape)
                                            .background(SuccessGreen),
                                        contentAlignment = Alignment.Center
                                    ) {
                                        Icon(
                                            imageVector = Icons.Rounded.CheckCircle,
                                            contentDescription = null,
                                            tint = Color.White,
                                            modifier = Modifier.size(14.dp)
                                        )
                                    }
                                }
                                Spacer(modifier = Modifier.width(10.dp))
                                Column {
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        horizontalArrangement = Arrangement.SpaceBetween
                                    ) {
                                        Text(
                                            text = "Route 201 (CBS ➔ Nashik Road)",
                                            fontSize = 13.sp,
                                            fontWeight = FontWeight.Bold,
                                            color = PrimaryLight
                                        )
                                        Text(
                                            text = "05:28 PM",
                                            fontSize = 12.sp,
                                            fontWeight = FontWeight.SemiBold,
                                            color = SecondaryTransitBlue
                                        )
                                    }
                                    Text(
                                        text = "Arrive Nashik Road Station at 05:52 PM • Fare ₹15",
                                        fontSize = 11.sp,
                                        color = OutlineLight
                                    )
                                }
                            }

                            Spacer(modifier = Modifier.height(14.dp))

                            // Traffic Bottleneck Alert
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clip(RoundedCornerShape(8.dp))
                                    .background(SurfaceContainerLowLight)
                                    .padding(8.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Icon(
                                    imageVector = Icons.Rounded.WarningAmber,
                                    contentDescription = null,
                                    tint = WarningAmber,
                                    modifier = Modifier.size(16.dp)
                                )
                                Spacer(modifier = Modifier.width(6.dp))
                                Text(
                                    text = "Dwarka Circle traffic cushion (+12 min) factored in.",
                                    fontSize = 11.sp,
                                    color = PrimaryLight
                                )
                            }

                            Spacer(modifier = Modifier.height(14.dp))

                            // Action Button
                            Button(
                                onClick = {
                                    onBookConnectionClick(
                                        selectedOrigin,
                                        if (selectedHub == IntermodalHubType.RAILWAY_STATION) "Nashik Road Station" else "Ozar Airport",
                                        estimatedFare
                                    )
                                },
                                modifier = Modifier.fillMaxWidth(),
                                shape = RoundedCornerShape(12.dp),
                                colors = ButtonDefaults.buttonColors(
                                    containerColor = SecondaryTransitBlue
                                )
                            ) {
                                Text(
                                    text = "Book Corridor Travel PIN (₹$estimatedFare)",
                                    fontSize = 14.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = Color.White
                                )
                                Spacer(modifier = Modifier.width(6.dp))
                                Icon(
                                    imageVector = Icons.AutoMirrored.Rounded.ArrowForward,
                                    contentDescription = null,
                                    tint = Color.White,
                                    modifier = Modifier.size(16.dp)
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}
