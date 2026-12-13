package com.citilink.etm.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.citilink.etm.data.local.entities.ManifestTicketEntity
import com.citilink.etm.ui.theme.PosAmber
import com.citilink.etm.ui.theme.PosCard
import com.citilink.etm.ui.theme.PosCardBorder
import com.citilink.etm.ui.theme.PosGreen
import com.citilink.etm.ui.theme.PosRed
import com.citilink.etm.ui.theme.PosTextPrimary
import com.citilink.etm.ui.theme.PosTextSecondary

/**
 * High-contrast boarding card displayed immediately upon entering PIN.
 * Shows passenger credentials, trip trajectory, and 1-tap [CONFIRM BOARD] button.
 */
@Composable
fun BoardingConfirmationCard(
    ticket: ManifestTicketEntity,
    onConfirmBoard: () -> Unit,
    onCancel: () -> Unit,
    modifier: Modifier = Modifier
) {
    val isAlreadyBoarded = ticket.isBoardedLocally
    val borderColor = if (isAlreadyBoarded) PosRed else if (ticket.isSeniorPool) PosAmber else PosGreen

    Box(
        modifier = modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(16.dp))
            .background(PosCard)
            .border(2.dp, borderColor, RoundedCornerShape(16.dp))
            .padding(16.dp)
    ) {
        Column {
            // Header Row: PIN & Pool Badge
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(
                        text = "PIN ",
                        color = PosTextSecondary,
                        fontSize = 14.sp,
                        fontWeight = FontWeight.Bold
                    )
                    Text(
                        text = ticket.allocatedPin ?: "---",
                        color = PosTextPrimary,
                        fontSize = 32.sp,
                        fontWeight = FontWeight.ExtraBold,
                        fontFamily = FontFamily.Monospace
                    )
                }

                if (ticket.isSeniorPool) {
                    Box(
                        modifier = Modifier
                            .clip(RoundedCornerShape(8.dp))
                            .background(PosAmber.copy(alpha = 0.2f))
                            .border(1.dp, PosAmber, RoundedCornerShape(8.dp))
                            .padding(horizontal = 8.dp, vertical = 4.dp)
                    ) {
                        Text(
                            text = "SENIOR 60+",
                            color = PosAmber,
                            fontSize = 12.sp,
                            fontWeight = FontWeight.Bold
                        )
                    }
                } else {
                    Box(
                        modifier = Modifier
                            .clip(RoundedCornerShape(8.dp))
                            .background(PosGreen.copy(alpha = 0.2f))
                            .border(1.dp, PosGreen, RoundedCornerShape(8.dp))
                            .padding(horizontal = 8.dp, vertical = 4.dp)
                    ) {
                        Text(
                            text = "${ticket.passengerCount} PAX",
                            color = PosGreen,
                            fontSize = 12.sp,
                            fontWeight = FontWeight.Bold
                        )
                    }
                }
            }

            Spacer(modifier = Modifier.height(12.dp))

            // Passenger Name & Ticket Number
            Text(
                text = ticket.passengerName,
                color = PosTextPrimary,
                fontSize = 18.sp,
                fontWeight = FontWeight.Bold
            )
            Text(
                text = "${ticket.ticketNumber} • ${ticket.passengerPhone}",
                color = PosTextSecondary,
                fontSize = 12.sp
            )

            Spacer(modifier = Modifier.height(10.dp))

            // Trajectory: Origin ➔ Destination
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(8.dp))
                    .background(Color(0xFF0F1520))
                    .padding(10.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column(modifier = Modifier.weight(1f)) {
                    Text(text = "FROM", color = PosTextSecondary, fontSize = 10.sp)
                    Text(text = ticket.fromStopName, color = PosTextPrimary, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                }
                Text(text = "➔", color = PosGreen, fontSize = 16.sp, modifier = Modifier.padding(horizontal = 8.dp))
                Column(modifier = Modifier.weight(1f)) {
                    Text(text = "TO", color = PosTextSecondary, fontSize = 10.sp)
                    Text(text = ticket.toStopName, color = PosTextPrimary, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                }
                Text(
                    text = "₹${ticket.fareAmount.toInt()}",
                    color = PosGreen,
                    fontSize = 18.sp,
                    fontWeight = FontWeight.Bold,
                    fontFamily = FontFamily.Monospace
                )
            }

            Spacer(modifier = Modifier.height(14.dp))

            // Action Buttons
            if (isAlreadyBoarded) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Icon(
                        imageVector = Icons.Default.Warning,
                        contentDescription = "Already Boarded",
                        tint = PosRed,
                        modifier = Modifier.size(24.dp)
                    )
                    Spacer(modifier = Modifier.width(8.dp))
                    Text(
                        text = "ALREADY BOARDED ON THIS TRIP",
                        color = PosRed,
                        fontSize = 13.sp,
                        fontWeight = FontWeight.Bold
                    )
                }
            } else {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Button(
                        onClick = onCancel,
                        colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF263248)),
                        shape = RoundedCornerShape(10.dp),
                        modifier = Modifier.weight(1f)
                    ) {
                        Text(text = "CANCEL", color = PosTextSecondary, fontWeight = FontWeight.Bold)
                    }

                    Button(
                        onClick = onConfirmBoard,
                        colors = ButtonDefaults.buttonColors(containerColor = PosGreen),
                        shape = RoundedCornerShape(10.dp),
                        modifier = Modifier.weight(2f)
                    ) {
                        Icon(
                            imageVector = Icons.Default.CheckCircle,
                            contentDescription = "Board",
                            tint = Color.Black,
                            modifier = Modifier.size(18.dp)
                        )
                        Spacer(modifier = Modifier.width(6.dp))
                        Text(
                            text = "CONFIRM BOARD",
                            color = Color.Black,
                            fontWeight = FontWeight.ExtraBold,
                            fontSize = 15.sp
                        )
                    }
                }
            }
        }
    }
}

