package com.citilink.etm.data.local.entities

import androidx.room.Entity
import androidx.room.Index
import androidx.room.PrimaryKey

/**
 * Append-only local queue of boarding events and cash transactions awaiting synchronization.
 */
@Entity(
    tableName = "local_boarding_events",
    indices = [
        Index(value = ["isSynced"])
    ]
)
data class LocalBoardingEventEntity(
    @PrimaryKey
    val clientEventId: String,
    val tripRunId: String,
    val eventType: String, // "BOARD" or "CASH_BOARD"
    val ticketId: String?,
    val pin: String?,
    val fromStopId: String,
    val fromStopName: String,
    val toStopId: String?,
    val toStopName: String?,
    val passengerCount: Int,
    val fareAmount: Double,
    val isSenior: Boolean,
    val deviceTimestamp: Long,
    val isSynced: Boolean = false,
    val syncedAt: Long? = null
)

