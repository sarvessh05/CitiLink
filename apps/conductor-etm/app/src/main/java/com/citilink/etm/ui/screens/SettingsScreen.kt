package com.citilink.etm.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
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
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Dns
import androidx.compose.material.icons.filled.Logout
import androidx.compose.material.icons.filled.Science
import androidx.compose.material.icons.filled.Storage
import androidx.compose.material.icons.filled.Sync
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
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
import com.citilink.etm.data.remote.ApiClient
import com.citilink.etm.data.repository.EtmRepository
import com.citilink.etm.ui.theme.PosAmber
import com.citilink.etm.ui.theme.PosBackground
import com.citilink.etm.ui.theme.PosCard
import com.citilink.etm.ui.theme.PosCardBorder
import com.citilink.etm.ui.theme.PosGreen
import com.citilink.etm.ui.theme.PosRed
import com.citilink.etm.ui.theme.PosTextPrimary
import com.citilink.etm.ui.theme.PosTextSecondary
import kotlinx.coroutines.launch

/**
 * Conductor ETM Diagnostics & Connectivity Configuration Screen.
 */
@Composable
fun SettingsScreen(
    repository: EtmRepository,
    onBack: () -> Unit,
    onLogout: () -> Unit
) {
    val scope = rememberCoroutineScope()
    var serverUrl by remember { mutableStateOf(ApiClient.baseUrl) }
    var mockEnabled by remember { mutableStateOf(repository.isMockMode) }

    val unboardedCount by repository.unboardedCountFlow.collectAsState(initial = 0)
    val boardedCount by repository.boardedCountFlow.collectAsState(initial = 0)
    val pendingSyncCount by repository.pendingSyncCountFlow.collectAsState(initial = 0)

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PosBackground)
            .padding(16.dp),
        verticalArrangement = Arrangement.SpaceBetween
    ) {
        Column {
            // Header Row
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically
            ) {
                IconButton(onClick = onBack) {
                    Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back", tint = PosTextPrimary)
                }
                Spacer(modifier = Modifier.width(8.dp))
                Text(
                    text = "ETM DIAGNOSTICS & SETTINGS",
                    color = PosTextPrimary,
                    fontSize = 16.sp,
                    fontWeight = FontWeight.Bold
                )
            }

            Spacer(modifier = Modifier.height(16.dp))

            // 1. Backend Server Connectivity Card
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(12.dp))
                    .background(PosCard)
                    .border(1.dp, PosCardBorder, RoundedCornerShape(12.dp))
                    .padding(14.dp)
            ) {
                Column {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Default.Dns, contentDescription = "Server", tint = PosGreen, modifier = Modifier.size(18.dp))
                        Spacer(modifier = Modifier.width(8.dp))
                        Text(text = "BACKEND SERVER URL", color = PosTextPrimary, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                    }
                    Text(
                        text = "Use 10.0.2.2 for Android Studio emulator, or Wi-Fi laptop IP (e.g. http://192.168.1.15:8000/api/v1/) for physical phone.",
                        color = PosTextSecondary,
                        fontSize = 11.sp
                    )

                    Spacer(modifier = Modifier.height(10.dp))

                    OutlinedTextField(
                        value = serverUrl,
                        onValueChange = {
                            serverUrl = it
                            ApiClient.baseUrl = it
                        },
                        singleLine = true,
                        colors = OutlinedTextFieldDefaults.colors(
                            focusedBorderColor = PosGreen,
                            unfocusedBorderColor = PosCardBorder,
                            focusedTextColor = PosTextPrimary,
                            unfocusedTextColor = PosTextPrimary
                        ),
                        modifier = Modifier.fillMaxWidth()
                    )
                }
            }

            Spacer(modifier = Modifier.height(12.dp))

            // 2. Mock Engine Toggle Card
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(12.dp))
                    .background(PosCard)
                    .border(1.dp, PosCardBorder, RoundedCornerShape(12.dp))
                    .padding(14.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Row(
                        modifier = Modifier.weight(1f),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Icon(Icons.Default.Science, contentDescription = "Mock", tint = PosAmber, modifier = Modifier.size(20.dp))
                        Spacer(modifier = Modifier.width(10.dp))
                        Column {
                            Text(text = "STANDALONE DEMO MODE", color = PosTextPrimary, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                            Text(text = "Simulates instant verify without backend server", color = PosTextSecondary, fontSize = 11.sp)
                        }
                    }

                    Switch(
                        checked = mockEnabled,
                        onCheckedChange = {
                            mockEnabled = it
                            repository.isMockMode = it
                        },
                        colors = SwitchDefaults.colors(
                            checkedThumbColor = PosAmber,
                            checkedTrackColor = PosAmber.copy(alpha = 0.3f),
                            uncheckedThumbColor = PosTextSecondary
                        )
                    )
                }
            }

            Spacer(modifier = Modifier.height(12.dp))

            // 3. Local Room SQLite Database Metrics Card
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(12.dp))
                    .background(PosCard)
                    .border(1.dp, PosCardBorder, RoundedCornerShape(12.dp))
                    .padding(14.dp)
            ) {
                Column {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Default.Storage, contentDescription = "DB", tint = PosGreen, modifier = Modifier.size(18.dp))
                        Spacer(modifier = Modifier.width(8.dp))
                        Text(text = "LOCAL ROOM SQLITE CACHE", color = PosTextPrimary, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                    }

                    Spacer(modifier = Modifier.height(8.dp))
                    Text(text = "• Active Route Manifest: ${boardedCount + unboardedCount} Tickets ($boardedCount Boarded, $unboardedCount Pending)", color = PosTextSecondary, fontSize = 12.sp)
                    Text(text = "• Pending Offline Boarding Syncs: $pendingSyncCount events", color = if (pendingSyncCount > 0) PosAmber else PosTextSecondary, fontSize = 12.sp)

                    Spacer(modifier = Modifier.height(10.dp))

                    Button(
                        onClick = {
                            scope.launch {
                                repository.flushOfflineQueue()
                            }
                        },
                        colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF26334D)),
                        shape = RoundedCornerShape(8.dp),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Icon(Icons.Default.Sync, contentDescription = "Flush", tint = PosTextPrimary, modifier = Modifier.size(16.dp))
                        Spacer(modifier = Modifier.width(6.dp))
                        Text(text = "FLUSH OFFLINE QUEUE TO BACKEND", color = PosTextPrimary, fontSize = 12.sp, fontWeight = FontWeight.Bold)
                    }
                }
            }
        }

        // Logout Button
        Button(
            onClick = onLogout,
            colors = ButtonDefaults.buttonColors(containerColor = PosRed.copy(alpha = 0.2f)),
            shape = RoundedCornerShape(12.dp),
            modifier = Modifier
                .fillMaxWidth()
                .height(50.dp)
                .border(1.dp, PosRed, RoundedCornerShape(12.dp))
        ) {
            Icon(Icons.Default.Logout, contentDescription = "Logout", tint = PosRed)
            Spacer(modifier = Modifier.width(8.dp))
            Text(text = "END TRIP & LOGOUT CONDUCTOR", color = PosRed, fontSize = 14.sp, fontWeight = FontWeight.Bold)
        }
    }
}

