package com.citilink.etm.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AltRoute
import androidx.compose.material.icons.filled.DirectionsBus
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.citilink.etm.data.remote.BusDto
import com.citilink.etm.data.remote.ConductorSetupResponse
import com.citilink.etm.data.remote.RouteDto
import com.citilink.etm.data.repository.EtmRepository
import com.citilink.etm.data.repository.MockEtmData
import com.citilink.etm.ui.theme.PosBackground
import com.citilink.etm.ui.theme.PosBlue
import com.citilink.etm.ui.theme.PosCard
import com.citilink.etm.ui.theme.PosCardBorder
import com.citilink.etm.ui.theme.PosGreen
import com.citilink.etm.ui.theme.PosTextPrimary
import com.citilink.etm.ui.theme.PosTextSecondary
import kotlinx.coroutines.launch

/**
 * Conductor Trip Setup Screen: Select Bus, Select Route, Select Direction, Tap [START TRIP].
 */
@Composable
fun TripSetupScreen(
    repository: EtmRepository,
    onTripStarted: () -> Unit,
    onOpenSettings: () -> Unit
) {
    val scope = rememberCoroutineScope()
    var setupData by remember { mutableStateOf<ConductorSetupResponse?>(null) }
    var selectedBus by remember { mutableStateOf<BusDto?>(null) }
    var selectedRoute by remember { mutableStateOf<RouteDto?>(null) }
    var direction by remember { mutableStateOf("UP") }
    var isLoading by remember { mutableStateOf(true) }
    var isStarting by remember { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        val res = repository.getSetupData()
        val data = res.getOrDefault(MockEtmData.mockSetupResponse)
        setupData = data
        selectedBus = data.buses.firstOrNull()
        selectedRoute = data.routes.firstOrNull()
        isLoading = false
    }

    fun startTrip() {
        val bus = selectedBus ?: return
        val route = selectedRoute ?: return
        isStarting = true
        scope.launch {
            repository.startTrip(
                busId = bus.id,
                busReg = bus.registrationNumber,
                busFleet = bus.fleetNumber,
                routeId = route.id,
                routeNumber = route.routeNumber,
                routeName = route.name,
                direction = direction,
                totalCapacity = bus.totalCapacity
            )
            isStarting = false
            onTripStarted()
        }
    }

    if (isLoading) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .background(PosBackground),
            contentAlignment = Alignment.Center
        ) {
            CircularProgressIndicator(color = PosGreen)
        }
        return
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PosBackground)
            .padding(16.dp),
        verticalArrangement = Arrangement.SpaceBetween
    ) {
        // Top Header
        Column {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column {
                    Text(
                        text = "NEW TRIP SETUP",
                        color = PosTextPrimary,
                        fontSize = 18.sp,
                        fontWeight = FontWeight.ExtraBold,
                        fontFamily = FontFamily.Monospace
                    )
                    Text(
                        text = "${setupData?.conductorName} • ${setupData?.employeeId}",
                        color = PosGreen,
                        fontSize = 12.sp,
                        fontWeight = FontWeight.SemiBold
                    )
                }

                IconButton(onClick = onOpenSettings) {
                    Icon(Icons.Default.Settings, contentDescription = "Settings", tint = PosTextSecondary)
                }
            }

            Spacer(modifier = Modifier.height(14.dp))

            // 1. Bus Selection
            Text(text = "1. ASSIGNED BUS:", color = PosTextSecondary, fontSize = 11.sp, fontWeight = FontWeight.Bold)
            Spacer(modifier = Modifier.height(6.dp))
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                setupData?.buses?.forEach { bus ->
                    val isSelected = selectedBus?.id == bus.id
                    Box(
                        modifier = Modifier
                            .weight(1f)
                            .clip(RoundedCornerShape(10.dp))
                            .background(if (isSelected) PosGreen.copy(alpha = 0.2f) else PosCard)
                            .border(
                                width = if (isSelected) 2.dp else 1.dp,
                                color = if (isSelected) PosGreen else PosCardBorder,
                                shape = RoundedCornerShape(10.dp)
                            )
                            .clickable { selectedBus = bus }
                            .padding(8.dp),
                        contentAlignment = Alignment.Center
                    ) {
                        Column(horizontalAlignment = Alignment.CenterHorizontally) {
                            Icon(
                                imageVector = Icons.Default.DirectionsBus,
                                contentDescription = "Bus",
                                tint = if (isSelected) PosGreen else PosTextSecondary,
                                modifier = Modifier.size(20.dp)
                            )
                            Text(
                                text = bus.fleetNumber,
                                color = if (isSelected) PosGreen else PosTextPrimary,
                                fontSize = 13.sp,
                                fontWeight = FontWeight.Bold
                            )
                            Text(
                                text = if (bus.isElectric) "EV 45 Pax" else "Diesel 60",
                                color = PosTextSecondary,
                                fontSize = 10.sp
                            )
                        }
                    }
                }
            }

            Spacer(modifier = Modifier.height(14.dp))

            // 2. Route Selection
            Text(text = "2. TRANSIT CORRIDOR:", color = PosTextSecondary, fontSize = 11.sp, fontWeight = FontWeight.Bold)
            Spacer(modifier = Modifier.height(6.dp))
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                setupData?.routes?.forEach { route ->
                    val isSelected = selectedRoute?.id == route.id
                    Box(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(12.dp))
                            .background(if (isSelected) PosBlue.copy(alpha = 0.2f) else PosCard)
                            .border(
                                width = if (isSelected) 2.dp else 1.dp,
                                color = if (isSelected) PosBlue else PosCardBorder,
                                shape = RoundedCornerShape(12.dp)
                            )
                            .clickable { selectedRoute = route }
                            .padding(12.dp)
                    ) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Box(
                                modifier = Modifier
                                    .size(36.dp)
                                    .clip(CircleShape)
                                    .background(if (isSelected) PosBlue else Color(0xFF26334D)),
                                contentAlignment = Alignment.Center
                            ) {
                                Icon(Icons.Default.AltRoute, contentDescription = "Route", tint = Color.White, modifier = Modifier.size(20.dp))
                            }
                            Spacer(modifier = Modifier.width(10.dp))
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    text = route.routeNumber,
                                    color = if (isSelected) PosBlue else PosTextPrimary,
                                    fontSize = 15.sp,
                                    fontWeight = FontWeight.Bold
                                )
                                Text(
                                    text = route.name,
                                    color = PosTextSecondary,
                                    fontSize = 12.sp
                                )
                            }
                            Text(
                                text = "${route.stops.size} Stops",
                                color = PosTextSecondary,
                                fontSize = 11.sp,
                                fontFamily = FontFamily.Monospace
                            )
                        }
                    }
                }
            }

            Spacer(modifier = Modifier.height(14.dp))

            // 3. Direction Toggle
            Text(text = "3. TRIP DIRECTION:", color = PosTextSecondary, fontSize = 11.sp, fontWeight = FontWeight.Bold)
            Spacer(modifier = Modifier.height(6.dp))
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                Box(
                    modifier = Modifier
                        .weight(1f)
                        .clip(RoundedCornerShape(10.dp))
                        .background(if (direction == "UP") PosGreen.copy(alpha = 0.2f) else PosCard)
                        .border(1.dp, if (direction == "UP") PosGreen else PosCardBorder, RoundedCornerShape(10.dp))
                        .clickable { direction = "UP" }
                        .padding(12.dp),
                    contentAlignment = Alignment.Center
                ) {
                    Text(
                        text = "OUTBOUND (UP)",
                        color = if (direction == "UP") PosGreen else PosTextSecondary,
                        fontSize = 13.sp,
                        fontWeight = FontWeight.Bold
                    )
                }

                Box(
                    modifier = Modifier
                        .weight(1f)
                        .clip(RoundedCornerShape(10.dp))
                        .background(if (direction == "DOWN") PosGreen.copy(alpha = 0.2f) else PosCard)
                        .border(1.dp, if (direction == "DOWN") PosGreen else PosCardBorder, RoundedCornerShape(10.dp))
                        .clickable { direction = "DOWN" }
                        .padding(12.dp),
                    contentAlignment = Alignment.Center
                ) {
                    Text(
                        text = "INBOUND (DOWN)",
                        color = if (direction == "DOWN") PosGreen else PosTextSecondary,
                        fontSize = 13.sp,
                        fontWeight = FontWeight.Bold
                    )
                }
            }
        }

        // Start Trip Button
        Button(
            onClick = { startTrip() },
            enabled = selectedBus != null && selectedRoute != null && !isStarting,
            colors = ButtonDefaults.buttonColors(containerColor = PosGreen),
            shape = RoundedCornerShape(14.dp),
            modifier = Modifier
                .fillMaxWidth()
                .height(56.dp)
        ) {
            if (isStarting) {
                CircularProgressIndicator(color = Color.Black, modifier = Modifier.size(24.dp))
            } else {
                Icon(Icons.Default.PlayArrow, contentDescription = "Start", tint = Color.Black)
                Spacer(modifier = Modifier.width(8.dp))
                Text(
                    text = "START TRIP & SYNC MANIFEST",
                    color = Color.Black,
                    fontSize = 16.sp,
                    fontWeight = FontWeight.ExtraBold
                )
            }
        }
    }
}

