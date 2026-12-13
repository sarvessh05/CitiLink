package com.citilink.etm.ui.screens

import androidx.compose.animation.AnimatedVisibility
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
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Dialpad
import androidx.compose.material.icons.filled.ListAlt
import androidx.compose.material.icons.filled.Payments
import androidx.compose.material.icons.filled.QrCode
import androidx.compose.material.icons.filled.QrCodeScanner
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.School
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Sync
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.ScrollableTabRow
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.material3.TextField
import androidx.compose.material3.TextFieldDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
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
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.citilink.etm.data.local.entities.ManifestTicketEntity
import com.citilink.etm.data.remote.ConductorPassVerifyResponse
import com.citilink.etm.data.remote.UpiQrGenerateResponse
import com.citilink.etm.data.repository.EtmRepository
import com.citilink.etm.data.repository.MockEtmData
import com.citilink.etm.ui.components.BoardingConfirmationCard
import com.citilink.etm.ui.components.CashBoardingSheet
import com.citilink.etm.ui.components.EtmKeypad
import com.citilink.etm.ui.components.OccupancyPill
import com.citilink.etm.ui.components.SoundboxChime
import com.citilink.etm.ui.theme.PosAmber
import com.citilink.etm.ui.theme.PosBackground
import com.citilink.etm.ui.theme.PosBlue
import com.citilink.etm.ui.theme.PosCard
import com.citilink.etm.ui.theme.PosCardBorder
import com.citilink.etm.ui.theme.PosGreen
import com.citilink.etm.ui.theme.PosRed
import com.citilink.etm.ui.theme.PosTextPrimary
import com.citilink.etm.ui.theme.PosTextSecondary
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/**
 * Conductor ETM Master Operating Screen.
 * Contains 5 high-speed operational modes:
 * 1. Travel PIN Keypad (Hero Mode)
 * 2. Quick Cash (2-Tap)
 * 3. Dynamic UPI QR Generator
 * 4. Pass & Digital QR Scanner
 * 5. Route Manifest & Offline Sync Queue
 */
@Composable
fun EtmMainScreen(
    repository: EtmRepository,
    onOpenSettings: () -> Unit
) {
    val scope = rememberCoroutineScope()

    val activeTrip by repository.activeTripFlow.collectAsState(initial = null)
    val manifestTickets by repository.manifestFlow.collectAsState(initial = emptyList())
    val unboardedCount by repository.unboardedCountFlow.collectAsState(initial = 0)
    val boardedCount by repository.boardedCountFlow.collectAsState(initial = 0)
    val pendingSyncCount by repository.pendingSyncCountFlow.collectAsState(initial = 0)

    var currentTabIndex by remember { mutableIntStateOf(0) }
    val tabTitles = listOf("PIN KEYPAD", "QUICK CASH", "UPI QR", "PASS SCAN", "MANIFEST")

    // State for PIN Keypad Tab
    var enteredPin by remember { mutableStateOf("") }
    var detectedTicket by remember { mutableStateOf<ManifestTicketEntity?>(null) }
    var soundboxMessage by remember { mutableStateOf<String?>(null) }
    var showSoundbox by remember { mutableStateOf(false) }

    // State for Dynamic UPI QR Tab
    var upiResponse by remember { mutableStateOf<UpiQrGenerateResponse?>(null) }
    var isGeneratingUpi by remember { mutableStateOf(false) }
    var isPollingUpi by remember { mutableStateOf(false) }

    // State for Pass Verification Tab
    var passSearchQuery by remember { mutableStateOf("CP-2026-STU-8821") }
    var verifiedPass by remember { mutableStateOf<ConductorPassVerifyResponse?>(null) }
    var isVerifyingPass by remember { mutableStateOf(false) }

    // Current stop tracker on route
    val currentRouteStops = MockEtmData.route12Stops
    var currentStopIndex by remember { mutableIntStateOf(0) }
    val currentStop = currentRouteStops.getOrElse(currentStopIndex) { currentRouteStops.first() }

    fun triggerSoundbox(msg: String) {
        soundboxMessage = msg
        showSoundbox = true
        scope.launch {
            delay(4000)
            showSoundbox = false
        }
    }

    // Auto-detect PIN on entry (2 digits for Senior pool, 3 digits for Standard pool)
    fun checkPinLookup(pin: String) {
        scope.launch {
            val tkt = repository.verifyPinLocally(pin)
            detectedTicket = tkt
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PosBackground)
    ) {
        // --- 1. Persistent Top Bar Header ---
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .background(PosCard)
                .padding(horizontal = 14.dp, vertical = 10.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(
                            text = activeTrip?.busFleet ?: "Bus #101",
                            color = PosGreen,
                            fontSize = 15.sp,
                            fontWeight = FontWeight.ExtraBold,
                            fontFamily = FontFamily.Monospace
                        )
                        Text(
                            text = " • ${activeTrip?.routeNumber ?: "Route 12"} (${activeTrip?.direction ?: "UP"})",
                            color = PosTextPrimary,
                            fontSize = 13.sp,
                            fontWeight = FontWeight.Bold
                        )
                    }

                    // Current Stop Pill (Tap to Advance Stop)
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        modifier = Modifier
                            .clickable {
                                currentStopIndex = (currentStopIndex + 1) % currentRouteStops.size
                            }
                            .padding(top = 2.dp)
                    ) {
                        Text(
                            text = "AT: ${currentStop.name}",
                            color = PosTextSecondary,
                            fontSize = 11.sp,
                            fontWeight = FontWeight.SemiBold
                        )
                        Text(
                            text = " (Tap to Next Stop ➔)",
                            color = PosBlue,
                            fontSize = 10.sp,
                            fontWeight = FontWeight.Bold
                        )
                    }
                }

                Row(verticalAlignment = Alignment.CenterVertically) {
                    OccupancyPill(
                        currentOccupancy = activeTrip?.currentOccupancy ?: 0,
                        totalCapacity = activeTrip?.totalCapacity ?: 45
                    )

                    IconButton(onClick = onOpenSettings, modifier = Modifier.size(36.dp)) {
                        Icon(Icons.Default.Settings, contentDescription = "Settings", tint = PosTextSecondary)
                    }
                }
            }
        }

        // Offline / Sync Queue Status Ribbon
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .background(if (pendingSyncCount > 0) PosAmber.copy(alpha = 0.2f) else Color(0xFF0F1722))
                .padding(horizontal = 14.dp, vertical = 4.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Box(
                    modifier = Modifier
                        .size(6.dp)
                        .clip(CircleShape)
                        .background(if (pendingSyncCount > 0) PosAmber else PosGreen)
                )
                Spacer(modifier = Modifier.width(6.dp))
                Text(
                    text = if (pendingSyncCount > 0) "$pendingSyncCount Offline Events Queued" else "ETM Synced • Sub-50ms Offline Cache Active",
                    color = if (pendingSyncCount > 0) PosAmber else PosTextSecondary,
                    fontSize = 11.sp,
                    fontWeight = FontWeight.SemiBold
                )
            }

            if (pendingSyncCount > 0) {
                Text(
                    text = "SYNC NOW",
                    color = PosAmber,
                    fontSize = 11.sp,
                    fontWeight = FontWeight.ExtraBold,
                    modifier = Modifier.clickable {
                        scope.launch {
                            repository.flushOfflineQueue()
                        }
                    }
                )
            }
        }

        // Live Soundbox Banner
        SoundboxChime(
            message = soundboxMessage,
            visible = showSoundbox,
            modifier = Modifier.padding(horizontal = 14.dp, vertical = 6.dp)
        )

        // --- 2. Operating Mode Tabs ---
        ScrollableTabRow(
            selectedTabIndex = currentTabIndex,
            containerColor = Color(0xFF101622),
            contentColor = PosTextPrimary,
            edgePadding = 8.dp,
            indicator = {},
            divider = {}
        ) {
            tabTitles.forEachIndexed { index, title ->
                val isSelected = currentTabIndex == index
                Tab(
                    selected = isSelected,
                    onClick = { currentTabIndex = index },
                    modifier = Modifier
                        .padding(horizontal = 4.dp, vertical = 6.dp)
                        .clip(RoundedCornerShape(8.dp))
                        .background(if (isSelected) PosGreen.copy(alpha = 0.2f) else Color.Transparent)
                        .border(1.dp, if (isSelected) PosGreen else Color.Transparent, RoundedCornerShape(8.dp))
                        .padding(horizontal = 10.dp, vertical = 6.dp)
                ) {
                    Text(
                        text = title,
                        color = if (isSelected) PosGreen else PosTextSecondary,
                        fontSize = 12.sp,
                        fontWeight = FontWeight.Bold
                    )
                }
            }
        }

        // --- 3. Tab Contents ---
        Box(
            modifier = Modifier
                .fillMaxSize()
                .padding(14.dp)
        ) {
            when (currentTabIndex) {
                // =========================================================
                // TAB 0: TRAVEL PIN KEYPAD (HERO MODE)
                // =========================================================
                0 -> {
                    Column(
                        modifier = Modifier.fillMaxSize(),
                        verticalArrangement = Arrangement.SpaceBetween
                    ) {
                        // Top Section: PIN Display Readout & Active Confirmation Card
                        Column(modifier = Modifier.fillMaxWidth()) {
                            // Large 58sp PIN Readout Display
                            Box(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clip(RoundedCornerShape(14.dp))
                                    .background(Color(0xFF0F1522))
                                    .border(2.dp, if (enteredPin.isNotEmpty()) PosGreen else PosCardBorder, RoundedCornerShape(14.dp))
                                    .padding(vertical = 12.dp, horizontal = 16.dp),
                                contentAlignment = Alignment.Center
                            ) {
                                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                    Text(
                                        text = "PASSENGER TRAVEL PIN",
                                        color = PosTextSecondary,
                                        fontSize = 11.sp,
                                        fontWeight = FontWeight.Bold
                                    )
                                    Text(
                                        text = if (enteredPin.isEmpty()) "---" else enteredPin,
                                        color = PosGreen,
                                        fontSize = 54.sp,
                                        fontWeight = FontWeight.ExtraBold,
                                        fontFamily = FontFamily.Monospace,
                                        letterSpacing = 6.sp
                                    )
                                    Text(
                                        text = "2 Digits: Senior (10-99) • 3 Digits: Standard (100-999)",
                                        color = PosTextSecondary,
                                        fontSize = 10.sp
                                    )
                                }
                            }

                            Spacer(modifier = Modifier.height(10.dp))

                            // If PIN found in local Room DB, render Confirmation Card
                            if (detectedTicket != null) {
                                BoardingConfirmationCard(
                                    ticket = detectedTicket!!,
                                    onConfirmBoard = {
                                        val tripId = activeTrip?.tripRunId ?: "trip-mock"
                                        scope.launch {
                                            val res = repository.confirmBoarding(
                                                tripRunId = tripId,
                                                pin = enteredPin,
                                                currentStopId = currentStop.id,
                                                currentStopName = currentStop.name
                                            )
                                            if (res.success) {
                                                triggerSoundbox("प्रवासी बोर्ड झाले: ${res.passengerName} (${res.passengerCount} Pax)")
                                                enteredPin = ""
                                                detectedTicket = null
                                            }
                                        }
                                    },
                                    onCancel = {
                                        enteredPin = ""
                                        detectedTicket = null
                                    }
                                )
                            }
                        }

                        // Bottom Section: 3x4 Big-Button Keypad
                        EtmKeypad(
                            onDigitClick = { digit ->
                                if (enteredPin.length < 3) {
                                    enteredPin += digit
                                    // Sub-50ms auto-check on length >= 2
                                    if (enteredPin.length >= 2) {
                                        checkPinLookup(enteredPin)
                                    }
                                }
                            },
                            onClearClick = {
                                enteredPin = ""
                                detectedTicket = null
                            },
                            onSubmitClick = {
                                if (enteredPin.isNotEmpty()) {
                                    checkPinLookup(enteredPin)
                                }
                            }
                        )
                    }
                }

                // =========================================================
                // TAB 1: QUICK CASH (2-TAP ISSUANCE)
                // =========================================================
                1 -> {
                    CashBoardingSheet(
                        stops = currentRouteStops,
                        originStopId = currentStop.id,
                        onIssueCash = { toStop, paxCount, isSenior ->
                            val tripId = activeTrip?.tripRunId ?: "trip-mock"
                            scope.launch {
                                val res = repository.issueCashTicket(
                                    tripRunId = tripId,
                                    fromStopId = currentStop.id,
                                    fromStopName = currentStop.name,
                                    toStopId = toStop.id,
                                    toStopName = toStop.name,
                                    passengerCount = paxCount,
                                    isSenior = isSenior
                                )
                                triggerSoundbox(res.soundboxMessage)
                            }
                        }
                    )
                }

                // =========================================================
                // TAB 2: DYNAMIC ON-BUS UPI QR GENERATOR
                // =========================================================
                2 -> {
                    Column(
                        modifier = Modifier
                            .fillMaxSize()
                            .clip(RoundedCornerShape(16.dp))
                            .background(PosCard)
                            .border(1.dp, PosCardBorder, RoundedCornerShape(16.dp))
                            .padding(16.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.SpaceBetween
                    ) {
                        Column(horizontalAlignment = Alignment.CenterHorizontally) {
                            Text(
                                text = "ON-BUS DYNAMIC UPI QR",
                                color = PosTextPrimary,
                                fontSize = 16.sp,
                                fontWeight = FontWeight.Bold
                            )
                            Text(
                                text = "Passenger scans with Google Pay / PhonePe / Paytm",
                                color = PosTextSecondary,
                                fontSize = 12.sp
                            )

                            Spacer(modifier = Modifier.height(14.dp))

                            if (upiResponse != null) {
                                // Dynamic UPI QR Screen Display
                                Box(
                                    modifier = Modifier
                                        .size(200.dp)
                                        .clip(RoundedCornerShape(12.dp))
                                        .background(Color.White)
                                        .padding(12.dp),
                                    contentAlignment = Alignment.Center
                                ) {
                                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                        Icon(
                                            imageVector = Icons.Default.QrCode,
                                            contentDescription = "QR Code",
                                            tint = Color.Black,
                                            modifier = Modifier.size(130.dp)
                                        )
                                        Text(
                                            text = "₹${upiResponse!!.fareAmount.toInt()} • ${upiResponse!!.passengerCount} PAX",
                                            color = Color.Black,
                                            fontSize = 14.sp,
                                            fontWeight = FontWeight.ExtraBold,
                                            fontFamily = FontFamily.Monospace
                                        )
                                        Text(
                                            text = "Ref: ${upiResponse!!.txnId.takeLast(8)}",
                                            color = Color.DarkGray,
                                            fontSize = 10.sp
                                        )
                                    }
                                }

                                Spacer(modifier = Modifier.height(10.dp))

                                Text(
                                    text = "Waiting for passenger payment confirmation...",
                                    color = PosAmber,
                                    fontSize = 12.sp,
                                    fontWeight = FontWeight.SemiBold
                                )
                            } else {
                                Box(
                                    modifier = Modifier
                                        .size(200.dp)
                                        .clip(RoundedCornerShape(12.dp))
                                        .background(Color(0xFF0F1522))
                                        .border(1.dp, PosCardBorder, RoundedCornerShape(12.dp)),
                                    contentAlignment = Alignment.Center
                                ) {
                                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                        Icon(Icons.Default.QrCodeScanner, contentDescription = "QR", tint = PosTextSecondary, modifier = Modifier.size(48.dp))
                                        Spacer(modifier = Modifier.height(8.dp))
                                        Text(text = "Tap Generate to show UPI QR", color = PosTextSecondary, fontSize = 12.sp)
                                    }
                                }
                            }
                        }

                        // Bottom Actions
                        Column(modifier = Modifier.fillMaxWidth()) {
                            if (upiResponse == null) {
                                Button(
                                    onClick = {
                                        val tripId = activeTrip?.tripRunId ?: "trip-mock"
                                        isGeneratingUpi = true
                                        scope.launch {
                                            val res = repository.generateUpiQr(
                                                tripRunId = tripId,
                                                fromStopId = currentStop.id,
                                                toStopId = currentRouteStops.last().id,
                                                passengerCount = 1,
                                                isSenior = false
                                            )
                                            isGeneratingUpi = false
                                            upiResponse = res.getOrNull()
                                        }
                                    },
                                    colors = ButtonDefaults.buttonColors(containerColor = PosBlue),
                                    shape = RoundedCornerShape(12.dp),
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .height(50.dp)
                                ) {
                                    if (isGeneratingUpi) {
                                        CircularProgressIndicator(color = Color.White, modifier = Modifier.size(20.dp))
                                    } else {
                                        Text(text = "GENERATE UPI QR (₹15.00)", color = Color.White, fontWeight = FontWeight.Bold)
                                    }
                                }
                            } else {
                                Button(
                                    onClick = {
                                        isPollingUpi = true
                                        scope.launch {
                                            val status = repository.pollUpiStatus(upiResponse!!.txnId)
                                            isPollingUpi = false
                                            val body = status.getOrNull()
                                            if (body?.status == "PAID") {
                                                triggerSoundbox(body.soundboxMessage ?: "Payment Confirmed")
                                                upiResponse = null
                                            }
                                        }
                                    },
                                    colors = ButtonDefaults.buttonColors(containerColor = PosGreen),
                                    shape = RoundedCornerShape(12.dp),
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .height(50.dp)
                                ) {
                                    if (isPollingUpi) {
                                        CircularProgressIndicator(color = Color.Black, modifier = Modifier.size(20.dp))
                                    } else {
                                        Text(text = "VERIFY PAYMENT & SOUND CHIME", color = Color.Black, fontWeight = FontWeight.ExtraBold)
                                    }
                                }
                            }
                        }
                    }
                }

                // =========================================================
                // TAB 3: STUDENT & MONTHLY DIGITAL PASS VERIFIER
                // =========================================================
                3 -> {
                    Column(
                        modifier = Modifier
                            .fillMaxSize()
                            .clip(RoundedCornerShape(16.dp))
                            .background(PosCard)
                            .border(1.dp, PosCardBorder, RoundedCornerShape(16.dp))
                            .padding(16.dp),
                        verticalArrangement = Arrangement.SpaceBetween
                    ) {
                        Column {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Icon(Icons.Default.School, contentDescription = "Pass", tint = PosAmber, modifier = Modifier.size(22.dp))
                                Spacer(modifier = Modifier.width(8.dp))
                                Text(text = "STUDENT & MONTHLY PASS VERIFIER", color = PosTextPrimary, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                            }
                            Text(text = "Scan passenger's digital QR or enter Pass Number", color = PosTextSecondary, fontSize = 11.sp)

                            Spacer(modifier = Modifier.height(14.dp))

                            // Pass Number Input
                            TextField(
                                value = passSearchQuery,
                                onValueChange = { passSearchQuery = it.uppercase() },
                                label = { Text("PASS NUMBER", color = PosTextSecondary) },
                                singleLine = true,
                                colors = TextFieldDefaults.colors(
                                    focusedContainerColor = Color(0xFF0F1522),
                                    unfocusedContainerColor = Color(0xFF0F1522),
                                    focusedTextColor = PosTextPrimary,
                                    unfocusedTextColor = PosTextPrimary,
                                    focusedIndicatorColor = PosGreen
                                ),
                                modifier = Modifier.fillMaxWidth()
                            )

                            Spacer(modifier = Modifier.height(12.dp))

                            // Pass Verification Result Card
                            if (verifiedPass != null) {
                                val p = verifiedPass!!
                                Box(
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .clip(RoundedCornerShape(12.dp))
                                        .background(if (p.isValid) Color(0xFF0D2518) else Color(0xFF2E0C12))
                                        .border(2.dp, if (p.isValid) PosGreen else PosRed, RoundedCornerShape(12.dp))
                                        .padding(14.dp)
                                ) {
                                    Column {
                                        Row(
                                            modifier = Modifier.fillMaxWidth(),
                                            horizontalArrangement = Arrangement.SpaceBetween
                                            ) {
                                            Text(
                                                text = if (p.isValid) "PASS ACTIVE" else "INVALID PASS",
                                                color = if (p.isValid) PosGreen else PosRed,
                                                fontWeight = FontWeight.ExtraBold,
                                                fontSize = 14.sp
                                            )
                                            Text(
                                                text = "${p.remainingDays} Days Left",
                                                color = PosTextPrimary,
                                                fontFamily = FontFamily.Monospace,
                                                fontSize = 12.sp
                                            )
                                        }

                                        Spacer(modifier = Modifier.height(8.dp))
                                        Text(text = p.passengerName ?: "Student Passenger", color = PosTextPrimary, fontSize = 16.sp, fontWeight = FontWeight.Bold)
                                        Text(text = p.institutionName ?: "K.T.H.M. College, Nashik", color = PosAmber, fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                                        Text(text = "Pass: ${p.passNumber}", color = PosTextSecondary, fontSize = 11.sp)
                                    }
                                }
                            }
                        }

                        // Verify Button
                        Button(
                            onClick = {
                                isVerifyingPass = true
                                scope.launch {
                                    val res = repository.verifyPass(qrPayload = null, passNumber = passSearchQuery)
                                    isVerifyingPass = false
                                    verifiedPass = res.getOrNull()
                                    if (verifiedPass?.isValid == true) {
                                        triggerSoundbox("विद्यार्थी पास वैध (Student Pass Valid)")
                                    }
                                }
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = PosAmber),
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier
                                .fillMaxWidth()
                                .height(50.dp)
                        ) {
                            if (isVerifyingPass) {
                                CircularProgressIndicator(color = Color.Black, modifier = Modifier.size(20.dp))
                            } else {
                                Text(text = "VERIFY PASS CREDENTIALS", color = Color.Black, fontWeight = FontWeight.ExtraBold)
                            }
                        }
                    }
                }

                // =========================================================
                // TAB 4: ROUTE MANIFEST ROSTER & OFFLINE QUEUE
                // =========================================================
                4 -> {
                    Column(modifier = Modifier.fillMaxSize()) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column {
                                Text(text = "ROUTE CORRIDOR MANIFEST", color = PosTextPrimary, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                                Text(text = "$boardedCount Boarded • $unboardedCount Pending", color = PosTextSecondary, fontSize = 12.sp)
                            }

                            Button(
                                onClick = {
                                    scope.launch {
                                        repository.flushOfflineQueue()
                                    }
                                },
                                colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF26334D)),
                                shape = RoundedCornerShape(8.dp)
                            ) {
                                Icon(Icons.Default.Sync, contentDescription = "Sync", tint = PosTextPrimary, modifier = Modifier.size(16.dp))
                                Spacer(modifier = Modifier.width(4.dp))
                                Text(text = "FORCE SYNC", color = PosTextPrimary, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                            }
                        }

                        Spacer(modifier = Modifier.height(10.dp))

                        LazyColumn(
                            modifier = Modifier.fillMaxSize(),
                            verticalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            items(manifestTickets) { ticket ->
                                Box(
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .clip(RoundedCornerShape(10.dp))
                                        .background(PosCard)
                                        .border(1.dp, if (ticket.isBoardedLocally) PosGreen.copy(alpha = 0.5f) else PosCardBorder, RoundedCornerShape(10.dp))
                                        .padding(12.dp)
                                ) {
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        horizontalArrangement = Arrangement.SpaceBetween,
                                        verticalAlignment = Alignment.CenterVertically
                                    ) {
                                        Column {
                                            Row(verticalAlignment = Alignment.CenterVertically) {
                                                Text(
                                                    text = "PIN ${ticket.allocatedPin ?: "---"}",
                                                    color = if (ticket.isSeniorPool) PosAmber else PosGreen,
                                                    fontSize = 15.sp,
                                                    fontWeight = FontWeight.ExtraBold,
                                                    fontFamily = FontFamily.Monospace
                                                )
                                                Spacer(modifier = Modifier.width(8.dp))
                                                Text(
                                                    text = ticket.passengerName,
                                                    color = PosTextPrimary,
                                                    fontSize = 13.sp,
                                                    fontWeight = FontWeight.SemiBold
                                                )
                                            }
                                            Text(
                                                text = "${ticket.fromStopName} ➔ ${ticket.toStopName}",
                                                color = PosTextSecondary,
                                                fontSize = 11.sp
                                            )
                                        }

                                        Box(
                                            modifier = Modifier
                                                .clip(RoundedCornerShape(6.dp))
                                                .background(if (ticket.isBoardedLocally) PosGreen.copy(alpha = 0.2f) else PosAmber.copy(alpha = 0.2f))
                                                .padding(horizontal = 8.dp, vertical = 4.dp)
                                        ) {
                                            Text(
                                                text = if (ticket.isBoardedLocally) "BOARDED" else "UNBOARDED",
                                                color = if (ticket.isBoardedLocally) PosGreen else PosAmber,
                                                fontSize = 10.sp,
                                                fontWeight = FontWeight.ExtraBold
                                            )
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

