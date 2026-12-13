package com.citilink.citizen.ui.components

import androidx.compose.foundation.background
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
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Call
import androidx.compose.material.icons.rounded.LocalPolice
import androidx.compose.material.icons.rounded.Warning
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.citilink.citizen.data.CitiLinkRepository
import com.citilink.citizen.data.remote.ApiSosAlertResponse
import com.citilink.citizen.ui.theme.AlertRed
import com.citilink.citizen.ui.theme.OccupancyFullContainer
import com.citilink.citizen.ui.theme.PrimaryLight
import com.citilink.citizen.ui.theme.SuccessGreen
import com.citilink.citizen.ui.theme.SurfaceLight
import kotlinx.coroutines.launch

@Composable
fun CitiLinkScaffold(
    selectedTab: CitizenNavTab,
    onTabSelected: (CitizenNavTab) -> Unit,
    cityName: String = "Nashik",
    screenSubtitle: String = "Live Radar",
    isDarkMode: Boolean = false,
    activePinCount: Int = 1,
    onCityClick: () -> Unit = {},
    onToggleDarkMode: () -> Unit = {},
    onProfileClick: () -> Unit = {},
    content: @Composable () -> Unit
) {
    var showSosDialog by remember { mutableStateOf(false) }
    var isTriggeringSos by remember { mutableStateOf(false) }
    var activeSosResponse by remember { mutableStateOf<ApiSosAlertResponse?>(null) }
    val coroutineScope = rememberCoroutineScope()

    Scaffold(
        topBar = {
            TopNavBar(
                cityName = cityName,
                currentScreenSubtitle = screenSubtitle,
                isDarkMode = isDarkMode,
                onCityClick = onCityClick,
                onToggleDarkMode = onToggleDarkMode,
                onProfileClick = onProfileClick,
                onSosClick = { showSosDialog = true }
            )
        },
        bottomBar = {
            BottomNavBar(
                selectedTab = selectedTab,
                onTabSelected = onTabSelected,
                activePinCount = activePinCount
            )
        },
        containerColor = if (isDarkMode) PrimaryLight else SurfaceLight
    ) { innerPadding ->
        Box(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding)
        ) {
            content()
        }
    }

    if (showSosDialog) {
        AlertDialog(
            onDismissRequest = {
                showSosDialog = false
                activeSosResponse = null
            },
            title = {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(
                        modifier = Modifier
                            .size(32.dp)
                            .clip(CircleShape)
                            .background(OccupancyFullContainer),
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(
                            imageVector = Icons.Rounded.Warning,
                            contentDescription = null,
                            tint = AlertRed,
                            modifier = Modifier.size(18.dp)
                        )
                    }
                    Spacer(modifier = Modifier.width(8.dp))
                    Text(
                        text = if (activeSosResponse != null) "🚨 DISTRESS BEACON ACTIVE" else "Emergency Transit SOS",
                        fontSize = 17.sp,
                        fontWeight = FontWeight.Bold,
                        color = if (activeSosResponse != null) AlertRed else PrimaryLight
                    )
                }
            },
            text = {
                Column {
                    if (activeSosResponse != null) {
                        Box(
                            modifier = Modifier
                                .fillMaxWidth()
                                .clip(RoundedCornerShape(8.dp))
                                .background(AlertRed.copy(alpha = 0.1f))
                                .padding(10.dp)
                        ) {
                            Column {
                                Text(
                                    text = "ALERT ID: ${activeSosResponse?.id?.take(16)}",
                                    fontSize = 11.sp,
                                    fontWeight = FontWeight.Black,
                                    color = AlertRed
                                )
                                Text(
                                    text = "Live GPS coordinates (19.9975, 73.7898) broadcast to Takkar Bazaar Depot Controller & Transit Police.",
                                    fontSize = 11.sp,
                                    color = PrimaryLight,
                                    modifier = Modifier.padding(top = 4.dp)
                                )
                            }
                        }
                    } else {
                        Text(
                            text = "Do you need urgent assistance? CitiLink will instantly alert the Nashik Central Depot Control and dispatch your live transit context.",
                            fontSize = 13.sp,
                            color = Color.DarkGray
                        )
                    }

                    Spacer(modifier = Modifier.height(14.dp))

                    // Police and Depot Phone Dialers
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(10.dp))
                            .background(SurfaceLight)
                            .padding(10.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Icon(
                            imageVector = Icons.Rounded.LocalPolice,
                            contentDescription = null,
                            tint = PrimaryLight,
                            modifier = Modifier.size(20.dp)
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Column {
                            Text(
                                text = "Transit Police & Central Depot",
                                fontSize = 12.sp,
                                fontWeight = FontWeight.Bold
                            )
                            Text(
                                text = "112 (Police) • 0253-2309308 (Central Depot)",
                                fontSize = 11.sp,
                                color = Color.Gray
                            )
                        }
                    }
                }
            },
            confirmButton = {
                if (activeSosResponse != null) {
                    Button(
                        onClick = {
                            activeSosResponse = null
                            showSosDialog = false
                        },
                        colors = ButtonDefaults.buttonColors(containerColor = SuccessGreen)
                    ) {
                        Text(text = "I Am Safe (Resolve)", fontWeight = FontWeight.Bold)
                    }
                } else {
                    Button(
                        onClick = {
                            if (!isTriggeringSos) {
                                isTriggeringSos = true
                                coroutineScope.launch {
                                    val alert = CitiLinkRepository.triggerEmergencySos(
                                        latitude = 19.9975,
                                        longitude = 73.7898,
                                        notes = "Citizen passenger emergency SOS trigger"
                                    )
                                    isTriggeringSos = false
                                    activeSosResponse = alert
                                }
                            }
                        },
                        colors = ButtonDefaults.buttonColors(containerColor = AlertRed),
                        enabled = !isTriggeringSos
                    ) {
                        if (isTriggeringSos) {
                            CircularProgressIndicator(
                                modifier = Modifier.size(16.dp),
                                color = Color.White,
                                strokeWidth = 2.dp
                            )
                            Spacer(modifier = Modifier.width(6.dp))
                            Text(text = "Broadcasting...", fontWeight = FontWeight.Bold)
                        } else {
                            Icon(
                                imageVector = Icons.Rounded.Call,
                                contentDescription = null,
                                tint = Color.White,
                                modifier = Modifier.size(16.dp)
                            )
                            Spacer(modifier = Modifier.width(6.dp))
                            Text(text = "Broadcast SOS", fontWeight = FontWeight.Bold)
                        }
                    }
                }
            },
            dismissButton = {
                OutlinedButton(onClick = {
                    showSosDialog = false
                    activeSosResponse = null
                }) {
                    Text(text = "Close")
                }
            }
        )
    }
}
