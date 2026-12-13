package com.citilink.etm.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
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
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Payments
import androidx.compose.material.icons.filled.Remove
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.citilink.etm.data.remote.StopBriefDto
import com.citilink.etm.ui.theme.PosAmber
import com.citilink.etm.ui.theme.PosBlue
import com.citilink.etm.ui.theme.PosCard
import com.citilink.etm.ui.theme.PosCardBorder
import com.citilink.etm.ui.theme.PosGreen
import com.citilink.etm.ui.theme.PosTextPrimary
import com.citilink.etm.ui.theme.PosTextSecondary

/**
 * 2-Tap High-Speed Quick Cash Boarding Component.
 * Tap destination stop + tap Issue Cash.
 */
@Composable
fun CashBoardingSheet(
    stops: List<StopBriefDto>,
    originStopId: String,
    onIssueCash: (toStop: StopBriefDto, paxCount: Int, isSenior: Boolean) -> Unit,
    modifier: Modifier = Modifier
) {
    // Exclude origin stop from destinations
    val destinationStops = remember(stops, originStopId) {
        stops.filter { it.id != originStopId }.ifEmpty { stops }
    }

    var selectedDestination by remember(destinationStops) {
        mutableStateOf(destinationStops.firstOrNull())
    }
    var passengerCount by remember { mutableIntStateOf(1) }
    var isSenior by remember { mutableStateOf(false) }

    val baseFarePerPax = if (isSenior) 7.50 else 15.00
    val totalFare = baseFarePerPax * passengerCount

    Column(
        modifier = modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(16.dp))
            .background(PosCard)
            .border(1.dp, PosCardBorder, RoundedCornerShape(16.dp))
            .padding(16.dp)
    ) {
        // Section Header
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Icon(Icons.Default.Payments, contentDescription = "Cash", tint = PosGreen, modifier = Modifier.size(20.dp))
                Spacer(modifier = Modifier.width(6.dp))
                Text(
                    text = "QUICK CASH BOARDING",
                    color = PosTextPrimary,
                    fontSize = 15.sp,
                    fontWeight = FontWeight.Bold
                )
            }

            // Senior 60+ Concession Switch
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(
                    text = "SENIOR",
                    color = if (isSenior) PosAmber else PosTextSecondary,
                    fontSize = 11.sp,
                    fontWeight = FontWeight.Bold
                )
                Spacer(modifier = Modifier.width(4.dp))
                Switch(
                    checked = isSenior,
                    onCheckedChange = { isSenior = it },
                    colors = SwitchDefaults.colors(
                        checkedThumbColor = PosAmber,
                        checkedTrackColor = PosAmber.copy(alpha = 0.3f),
                        uncheckedThumbColor = PosTextSecondary,
                        uncheckedTrackColor = Color(0xFF1B2433)
                    )
                )
            }
        }

        Spacer(modifier = Modifier.height(10.dp))
        Text(text = "SELECT DESTINATION STOP (1 TAP):", color = PosTextSecondary, fontSize = 11.sp, fontWeight = FontWeight.SemiBold)
        Spacer(modifier = Modifier.height(6.dp))

        // Destination Quick-Select Grid
        LazyVerticalGrid(
            columns = GridCells.Fixed(2),
            modifier = Modifier
                .fillMaxWidth()
                .height(140.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            items(destinationStops) { stop ->
                val isSelected = selectedDestination?.id == stop.id
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(10.dp))
                        .background(if (isSelected) PosBlue.copy(alpha = 0.25f) else Color(0xFF131B27))
                        .border(
                            width = if (isSelected) 2.dp else 1.dp,
                            color = if (isSelected) PosBlue else PosCardBorder,
                            shape = RoundedCornerShape(10.dp)
                        )
                        .clickable { selectedDestination = stop }
                        .padding(horizontal = 10.dp, vertical = 8.dp),
                    contentAlignment = Alignment.CenterStart
                ) {
                    Column {
                        Text(
                            text = stop.name,
                            color = if (isSelected) PosBlue else PosTextPrimary,
                            fontSize = 13.sp,
                            fontWeight = FontWeight.Bold,
                            maxLines = 1
                        )
                        Text(
                            text = "Stage #${stop.sequenceOrder} • ${stop.distanceFromOriginKm} km",
                            color = PosTextSecondary,
                            fontSize = 10.sp
                        )
                    }
                }
            }
        }

        Spacer(modifier = Modifier.height(12.dp))

        // Passenger Stepper & Total Fare Preview
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            // Pax Stepper
            Row(
                modifier = Modifier
                    .clip(RoundedCornerShape(10.dp))
                    .background(Color(0xFF131B27))
                    .border(1.dp, PosCardBorder, RoundedCornerShape(10.dp))
                    .padding(horizontal = 4.dp, vertical = 2.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                IconButton(
                    onClick = { if (passengerCount > 1) passengerCount-- },
                    modifier = Modifier.size(36.dp)
                ) {
                    Icon(Icons.Default.Remove, contentDescription = "Decrease", tint = PosTextPrimary)
                }

                Text(
                    text = "$passengerCount PAX",
                    color = PosTextPrimary,
                    fontSize = 15.sp,
                    fontWeight = FontWeight.Bold,
                    fontFamily = FontFamily.Monospace,
                    modifier = Modifier.padding(horizontal = 8.dp)
                )

                IconButton(
                    onClick = { if (passengerCount < 10) passengerCount++ },
                    modifier = Modifier.size(36.dp)
                ) {
                    Icon(Icons.Default.Add, contentDescription = "Increase", tint = PosTextPrimary)
                }
            }

            // Fare preview
            Column(horizontalAlignment = Alignment.End) {
                Text(text = "TOTAL FARE", color = PosTextSecondary, fontSize = 10.sp)
                Text(
                    text = "₹${totalFare.toInt()}",
                    color = PosGreen,
                    fontSize = 24.sp,
                    fontWeight = FontWeight.ExtraBold,
                    fontFamily = FontFamily.Monospace
                )
            }
        }

        Spacer(modifier = Modifier.height(14.dp))

        // Big Issue Cash Button
        Button(
            onClick = {
                selectedDestination?.let { toStop ->
                    onIssueCash(toStop, passengerCount, isSenior)
                }
            },
            enabled = selectedDestination != null,
            colors = ButtonDefaults.buttonColors(containerColor = PosGreen),
            shape = RoundedCornerShape(12.dp),
            modifier = Modifier
                .fillMaxWidth()
                .height(52.dp)
        ) {
            Icon(Icons.Default.Payments, contentDescription = "Issue Cash", tint = Color.Black)
            Spacer(modifier = Modifier.width(8.dp))
            Text(
                text = "ISSUE CASH TICKET  ₹${totalFare.toInt()}",
                color = Color.Black,
                fontSize = 16.sp,
                fontWeight = FontWeight.ExtraBold
            )
        }
    }
}

