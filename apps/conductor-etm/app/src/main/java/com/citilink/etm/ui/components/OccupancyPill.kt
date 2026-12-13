package com.citilink.etm.ui.components

import androidx.compose.animation.animateColorAsState
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.citilink.etm.ui.theme.PosGreen
import com.citilink.etm.ui.theme.PosOrange
import com.citilink.etm.ui.theme.PosRed
import com.citilink.etm.ui.theme.PosTextPrimary

/**
 * Top-bar live onboard occupancy pill showing live passenger count vs bus capacity.
 */
@Composable
fun OccupancyPill(
    currentOccupancy: Int,
    totalCapacity: Int,
    modifier: Modifier = Modifier
) {
    val ratio = if (totalCapacity > 0) currentOccupancy.toFloat() / totalCapacity else 0f
    val (statusColor, statusLabel) = when {
        ratio > 0.90f -> PosRed to "FULL"
        ratio > 0.60f -> PosOrange to "BUSY"
        else -> PosGreen to "SEATS"
    }

    val animatedColor by animateColorAsState(targetValue = statusColor, label = "occupancyColor")

    Row(
        modifier = modifier
            .clip(RoundedCornerShape(20.dp))
            .background(animatedColor.copy(alpha = 0.15f))
            .border(1.dp, animatedColor.copy(alpha = 0.5f), RoundedCornerShape(20.dp))
            .padding(horizontal = 12.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Box(
            modifier = Modifier
                .size(8.dp)
                .clip(CircleShape)
                .background(animatedColor)
        )
        Spacer(modifier = Modifier.width(6.dp))
        Text(
            text = "$currentOccupancy / $totalCapacity Pax",
            color = PosTextPrimary,
            fontSize = 13.sp,
            fontWeight = FontWeight.Bold,
            fontFamily = FontFamily.Monospace
        )
        Spacer(modifier = Modifier.width(6.dp))
        Text(
            text = "• $statusLabel",
            color = animatedColor,
            fontSize = 11.sp,
            fontWeight = FontWeight.ExtraBold
        )
    }
}

