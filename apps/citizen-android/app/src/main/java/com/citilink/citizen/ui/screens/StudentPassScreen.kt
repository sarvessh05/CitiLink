package com.citilink.citizen.ui.screens

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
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
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.rounded.AccountCircle
import androidx.compose.material.icons.rounded.Badge
import androidx.compose.material.icons.rounded.CheckCircle
import androidx.compose.material.icons.rounded.CloudUpload
import androidx.compose.material.icons.rounded.HourglassTop
import androidx.compose.material.icons.rounded.QrCode2
import androidx.compose.material.icons.rounded.School
import androidx.compose.material.icons.rounded.Security
import androidx.compose.material.icons.rounded.Verified
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.citilink.citizen.data.CitiLinkRepository
import com.citilink.citizen.data.local.CachedPass
import com.citilink.citizen.ui.components.BentoCard
import com.citilink.citizen.ui.components.QrCodeModal
import com.citilink.citizen.ui.theme.AlertRed
import com.citilink.citizen.ui.theme.OutlineLight
import com.citilink.citizen.ui.theme.OutlineVariantLight
import com.citilink.citizen.ui.theme.PrimaryLight
import com.citilink.citizen.ui.theme.SecondaryContainerBlue
import com.citilink.citizen.ui.theme.SecondaryTransitBlue
import com.citilink.citizen.ui.theme.SeniorGold
import com.citilink.citizen.ui.theme.SuccessGreen
import com.citilink.citizen.ui.theme.SurfaceContainerHighLight
import com.citilink.citizen.ui.theme.SurfaceContainerLowLight
import com.citilink.citizen.ui.theme.SurfaceContainerLowestLight
import com.citilink.citizen.ui.theme.SurfaceLight
import com.citilink.citizen.ui.theme.WarningAmber

@Composable
fun StudentPassScreen(
    onBackClick: () -> Unit,
    modifier: Modifier = Modifier
) {
    var studentName by remember { mutableStateOf("Rahul Sharma") }
    var institutionName by remember { mutableStateOf("K.T.H.M. College, Gangapur Road") }
    var idCardUploaded by remember { mutableStateOf(true) }
    var bonafideUploaded by remember { mutableStateOf(true) }

    var currentPass by remember {
        mutableStateOf(
            CitiLinkRepository.getActivePass() ?: CachedPass(
                passNumber = "PASS-STU-2026-8812",
                studentName = "Rahul Sharma",
                institution = "K.T.H.M. Arts, Science & Commerce College",
                passType = "STUDENT_CONCESSION",
                status = "APPROVED",
                validUntil = "31 May 2027",
                discountPercent = 50
            )
        )
    }

    var showQrModal by remember { mutableStateOf(false) }

    // Dynamic Rotating Security Ring 5-min epoch colors
    val epochColors = remember {
        listOf(
            Pair(Color(0xFF00E5FF), Color(0xFF0052D4)), // Cyan / Deep Blue
            Pair(Color(0xFF00E676), Color(0xFF00796B)), // Neon Mint / Emerald
            Pair(Color(0xFFFFD700), Color(0xFFFF6D00)), // Solar Gold / Amber
            Pair(Color(0xFFE040FB), Color(0xFF7C4DFF))  // Violet / Indigo
        )
    }
    val currentMinute = remember { (System.currentTimeMillis() / (1000 * 60 * 5)) % epochColors.size }
    val (primaryRingColor, secondaryRingColor) = epochColors[currentMinute.toInt()]

    // Infinite rotation for anti-fraud visual inspection
    val infiniteTransition = rememberInfiniteTransition(label = "SecurityRingSpin")
    val ringRotationAngle by infiniteTransition.animateFloat(
        initialValue = 0f,
        targetValue = 360f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 6000, easing = LinearEasing)
        ),
        label = "RingRotation"
    )

    Surface(
        modifier = modifier.fillMaxSize(),
        color = SurfaceLight
    ) {
        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            // 1. Navigation Top Header
            item {
                Spacer(modifier = Modifier.height(6.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    IconButton(
                        onClick = onBackClick,
                        modifier = Modifier
                            .size(38.dp)
                            .clip(RoundedCornerShape(10.dp))
                            .background(SurfaceContainerLowestLight)
                    ) {
                        Icon(
                            imageVector = Icons.AutoMirrored.Rounded.ArrowBack,
                            contentDescription = "Back",
                            tint = PrimaryLight,
                            modifier = Modifier.size(18.dp)
                        )
                    }

                    Spacer(modifier = Modifier.width(10.dp))

                    Column {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text(
                                text = "Digital Student Concession",
                                fontSize = 17.sp,
                                fontWeight = FontWeight.Bold,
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
                                    text = "50% OFF",
                                    fontSize = 9.sp,
                                    fontWeight = FontWeight.ExtraBold,
                                    color = Color.White
                                )
                            }
                        }
                        Text(
                            text = "NMPML CitiLink Student Transit Pass",
                            fontSize = 11.sp,
                            color = OutlineLight
                        )
                    }
                }
            }

            // 2. Active Digital Anti-Fraud Pass Display (When Approved)
            if (currentPass.status == "APPROVED") {
                item {
                    BentoCard(
                        backgroundColor = Color(0xFF0F172A),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Column(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalAlignment = Alignment.CenterHorizontally
                        ) {
                            // Top Bar inside Card
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceBetween,
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    Icon(
                                        imageVector = Icons.Rounded.School,
                                        contentDescription = null,
                                        tint = Color(0xFF38BDF8),
                                        modifier = Modifier.size(18.dp)
                                    )
                                    Spacer(modifier = Modifier.width(6.dp))
                                    Text(
                                        text = "NMPML STUDENT PASS",
                                        fontSize = 12.sp,
                                        fontWeight = FontWeight.Black,
                                        color = Color.White,
                                        letterSpacing = 0.5.sp
                                    )
                                }

                                Box(
                                    modifier = Modifier
                                        .clip(RoundedCornerShape(999.dp))
                                        .background(SuccessGreen.copy(alpha = 0.2f))
                                        .border(1.dp, SuccessGreen, RoundedCornerShape(999.dp))
                                        .padding(horizontal = 8.dp, vertical = 2.dp)
                                ) {
                                    Text(
                                        text = "● VERIFIED ACTIVE",
                                        fontSize = 9.sp,
                                        fontWeight = FontWeight.ExtraBold,
                                        color = SuccessGreen
                                    )
                                }
                            }

                            Spacer(modifier = Modifier.height(18.dp))

                            // Dynamic Anti-Fraud Rotating Security Ring
                            Box(
                                modifier = Modifier
                                    .size(110.dp)
                                    .clip(CircleShape),
                                contentAlignment = Alignment.Center
                            ) {
                                // Rotating outer gradient border
                                Box(
                                    modifier = Modifier
                                        .fillMaxSize()
                                        .rotate(ringRotationAngle)
                                        .background(
                                            Brush.sweepGradient(
                                                listOf(
                                                    primaryRingColor,
                                                    secondaryRingColor,
                                                    Color.White,
                                                    primaryRingColor
                                                )
                                            )
                                        )
                                )

                                // Inner core
                                Box(
                                    modifier = Modifier
                                        .size(98.dp)
                                        .clip(CircleShape)
                                        .background(Color(0xFF0F172A)),
                                    contentAlignment = Alignment.Center
                                ) {
                                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                        Icon(
                                            imageVector = Icons.Rounded.Verified,
                                            contentDescription = null,
                                            tint = primaryRingColor,
                                            modifier = Modifier.size(34.dp)
                                        )
                                        Text(
                                            text = "5-MIN RING",
                                            fontSize = 8.sp,
                                            fontWeight = FontWeight.Black,
                                            color = Color.LightGray
                                        )
                                    }
                                }
                            }

                            Spacer(modifier = Modifier.height(16.dp))

                            // Passenger Information
                            Text(
                                text = currentPass.studentName,
                                fontSize = 18.sp,
                                fontWeight = FontWeight.ExtraBold,
                                color = Color.White
                            )

                            Text(
                                text = currentPass.institution,
                                fontSize = 12.sp,
                                color = Color.LightGray,
                                textAlign = TextAlign.Center,
                                modifier = Modifier.padding(horizontal = 12.dp)
                            )

                            Spacer(modifier = Modifier.height(12.dp))

                            // Pass metadata chips
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceEvenly
                            ) {
                                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                    Text(text = "PASS NUMBER", fontSize = 9.sp, color = Color.Gray, fontWeight = FontWeight.Bold)
                                    Text(text = currentPass.passNumber, fontSize = 11.sp, color = Color.White, fontWeight = FontWeight.Bold)
                                }
                                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                    Text(text = "CONCESSION", fontSize = 9.sp, color = Color.Gray, fontWeight = FontWeight.Bold)
                                    Text(text = "50% Bus Fare", fontSize = 11.sp, color = SeniorGold, fontWeight = FontWeight.Bold)
                                }
                                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                    Text(text = "VALID UNTIL", fontSize = 9.sp, color = Color.Gray, fontWeight = FontWeight.Bold)
                                    Text(text = currentPass.validUntil, fontSize = 11.sp, color = SuccessGreen, fontWeight = FontWeight.Bold)
                                }
                            }

                            Spacer(modifier = Modifier.height(16.dp))

                            // Show Offline QR Action Button
                            Button(
                                onClick = { showQrModal = true },
                                modifier = Modifier.fillMaxWidth(),
                                shape = RoundedCornerShape(12.dp),
                                colors = ButtonDefaults.buttonColors(containerColor = SecondaryTransitBlue)
                            ) {
                                Icon(
                                    imageVector = Icons.Rounded.QrCode2,
                                    contentDescription = null,
                                    tint = Color.White,
                                    modifier = Modifier.size(18.dp)
                                )
                                Spacer(modifier = Modifier.width(8.dp))
                                Text(
                                    text = "Show Anti-Fraud Offline QR",
                                    fontSize = 13.sp,
                                    fontWeight = FontWeight.Bold,
                                    color = Color.White
                                )
                            }
                        }
                    }
                }
            } else {
                // Application Status Card (Under Review)
                item {
                    BentoCard(
                        backgroundColor = SurfaceContainerLowestLight
                    ) {
                        Column(modifier = Modifier.fillMaxWidth()) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Box(
                                    modifier = Modifier
                                        .size(38.dp)
                                        .clip(CircleShape)
                                        .background(WarningAmber.copy(alpha = 0.15f)),
                                    contentAlignment = Alignment.Center
                                ) {
                                    Icon(
                                        imageVector = Icons.Rounded.HourglassTop,
                                        contentDescription = null,
                                        tint = WarningAmber,
                                        modifier = Modifier.size(20.dp)
                                    )
                                }
                                Spacer(modifier = Modifier.width(10.dp))
                                Column {
                                    Text(
                                        text = "Application Under Review",
                                        fontSize = 15.sp,
                                        fontWeight = FontWeight.Bold,
                                        color = PrimaryLight
                                    )
                                    Text(
                                        text = "Depot Officer verifying college credentials",
                                        fontSize = 11.sp,
                                        color = OutlineLight
                                    )
                                }
                            }

                            Spacer(modifier = Modifier.height(12.dp))

                            Text(
                                text = "Your Bonafide and College ID card have been uploaded to NMPML Depot verification queue. Typical approval time is within 2 hours.",
                                fontSize = 12.sp,
                                color = PrimaryLight
                            )

                            Spacer(modifier = Modifier.height(12.dp))

                            // Simulator Action Button to Approve Pass for Demo
                            Button(
                                onClick = {
                                    val approvedPass = currentPass.copy(status = "APPROVED")
                                    currentPass = approvedPass
                                    CitiLinkRepository.savePass(approvedPass)
                                },
                                modifier = Modifier.fillMaxWidth(),
                                shape = RoundedCornerShape(10.dp),
                                colors = ButtonDefaults.buttonColors(containerColor = SuccessGreen)
                            ) {
                                Icon(
                                    imageVector = Icons.Rounded.CheckCircle,
                                    contentDescription = null,
                                    tint = Color.White,
                                    modifier = Modifier.size(16.dp)
                                )
                                Spacer(modifier = Modifier.width(6.dp))
                                Text(
                                    text = "Simulate Depot Officer Approval",
                                    fontSize = 12.sp,
                                    fontWeight = FontWeight.Bold
                                )
                            }
                        }
                    }
                }
            }

            // 3. Application & Document Upload Section
            item {
                BentoCard(
                    backgroundColor = SurfaceContainerLowestLight
                ) {
                    Column(modifier = Modifier.fillMaxWidth()) {
                        Text(
                            text = "College & Document Details",
                            fontSize = 15.sp,
                            fontWeight = FontWeight.Bold,
                            color = PrimaryLight
                        )
                        Text(
                            text = "Required for student concession validation",
                            fontSize = 11.sp,
                            color = OutlineLight
                        )

                        Spacer(modifier = Modifier.height(14.dp))

                        // Full Name
                        OutlinedTextField(
                            value = studentName,
                            onValueChange = { studentName = it },
                            label = { Text("Student Full Name") },
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(10.dp),
                            colors = OutlinedTextFieldDefaults.colors(
                                focusedBorderColor = SecondaryTransitBlue,
                                unfocusedBorderColor = OutlineVariantLight
                            ),
                            leadingIcon = {
                                Icon(imageVector = Icons.Rounded.AccountCircle, contentDescription = null, tint = SecondaryTransitBlue)
                            }
                        )

                        Spacer(modifier = Modifier.height(10.dp))

                        // Institution Name
                        OutlinedTextField(
                            value = institutionName,
                            onValueChange = { institutionName = it },
                            label = { Text("College / University Name") },
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(10.dp),
                            colors = OutlinedTextFieldDefaults.colors(
                                focusedBorderColor = SecondaryTransitBlue,
                                unfocusedBorderColor = OutlineVariantLight
                            ),
                            leadingIcon = {
                                Icon(imageVector = Icons.Rounded.School, contentDescription = null, tint = SecondaryTransitBlue)
                            }
                        )

                        Spacer(modifier = Modifier.height(14.dp))

                        // Document 1: College ID Card
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .clip(RoundedCornerShape(10.dp))
                                .background(SurfaceContainerLowLight)
                                .clickable { idCardUploaded = !idCardUploaded }
                                .padding(12.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Icon(
                                    imageVector = Icons.Rounded.Badge,
                                    contentDescription = null,
                                    tint = if (idCardUploaded) SuccessGreen else OutlineLight,
                                    modifier = Modifier.size(20.dp)
                                )
                                Spacer(modifier = Modifier.width(10.dp))
                                Column {
                                    Text(
                                        text = "College ID Card Photo",
                                        fontSize = 13.sp,
                                        fontWeight = FontWeight.Bold,
                                        color = PrimaryLight
                                    )
                                    Text(
                                        text = if (idCardUploaded) "kthm_student_id.jpg • Uploaded ✓" else "Tap to choose photo",
                                        fontSize = 11.sp,
                                        color = if (idCardUploaded) SuccessGreen else OutlineLight
                                    )
                                }
                            }

                            Icon(
                                imageVector = if (idCardUploaded) Icons.Rounded.CheckCircle else Icons.Rounded.CloudUpload,
                                contentDescription = null,
                                tint = if (idCardUploaded) SuccessGreen else SecondaryTransitBlue,
                                modifier = Modifier.size(20.dp)
                            )
                        }

                        Spacer(modifier = Modifier.height(8.dp))

                        // Document 2: Bonafide Certificate
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .clip(RoundedCornerShape(10.dp))
                                .background(SurfaceContainerLowLight)
                                .clickable { bonafideUploaded = !bonafideUploaded }
                                .padding(12.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Icon(
                                    imageVector = Icons.Rounded.Security,
                                    contentDescription = null,
                                    tint = if (bonafideUploaded) SuccessGreen else OutlineLight,
                                    modifier = Modifier.size(20.dp)
                                )
                                Spacer(modifier = Modifier.width(10.dp))
                                Column {
                                    Text(
                                        text = "Bonafide / Current Fee Receipt",
                                        fontSize = 13.sp,
                                        fontWeight = FontWeight.Bold,
                                        color = PrimaryLight
                                    )
                                    Text(
                                        text = if (bonafideUploaded) "kthm_bonafide_2026.pdf • Uploaded ✓" else "Tap to choose document",
                                        fontSize = 11.sp,
                                        color = if (bonafideUploaded) SuccessGreen else OutlineLight
                                    )
                                }
                            }

                            Icon(
                                imageVector = if (bonafideUploaded) Icons.Rounded.CheckCircle else Icons.Rounded.CloudUpload,
                                contentDescription = null,
                                tint = if (bonafideUploaded) SuccessGreen else SecondaryTransitBlue,
                                modifier = Modifier.size(20.dp)
                            )
                        }

                        Spacer(modifier = Modifier.height(14.dp))

                        // Submit Application Button
                        Button(
                            onClick = {
                                val newPass = CachedPass(
                                    passNumber = "PASS-STU-2026-${(1000..9999).random()}",
                                    studentName = studentName,
                                    institution = institutionName,
                                    passType = "STUDENT_CONCESSION",
                                    status = "UNDER_REVIEW",
                                    validUntil = "31 May 2027",
                                    discountPercent = 50
                                )
                                currentPass = newPass
                                CitiLinkRepository.savePass(newPass)
                            },
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(12.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = SecondaryTransitBlue)
                        ) {
                            Text(
                                text = "Submit Pass Renewal / Application",
                                fontSize = 13.sp,
                                fontWeight = FontWeight.Bold,
                                color = Color.White
                            )
                        }
                    }
                }
            }

            item {
                Spacer(modifier = Modifier.height(30.dp))
            }
        }
    }

    // Modal QR Code for Conductor Scanner
    if (showQrModal) {
        QrCodeModal(
            pin = currentPass.passNumber,
            routeNumber = "ALL-CORRIDORS PASS",
            onDismissRequest = { showQrModal = false }
        )
    }
}
