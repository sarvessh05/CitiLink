package com.citilink.etm.data.local.entities

import androidx.room.Entity
import androidx.room.Index
import androidx.room.PrimaryKey

/**
 * Cached route corridor manifest ticket stored in local Room DB for sub-50ms offline verification.
 */
@Entity(
    tableName = "manifest_tickets",
    indices = [
        Index(value = ["allocatedPin"]),
        Index(value = ["ticketId"])
    ]
)
data class ManifestTicketEntity(
    @PrimaryKey
    val ticketId: String,
    val ticketNumber: String,
    val allocatedPin: String?,
    val isSeniorPool: Boolean,
    val passengerName: String,
    val passengerPhone: String,
    val passengerCount: Int,
    val fromStopId: String,
    val fromStopName: String,
    val toStopId: String,
    val toStopName: String,
    val fromStopSequence: Int,
    val toStopSequence: Int,
    val fareAmount: Double,
    val ticketStatus: String,
    val isBoardedLocally: Boolean = false,
    val boardedAt: Long? = null,
    val validUntil: Long
)

