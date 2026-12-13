package com.citilink.etm.data.local.entities

import androidx.room.Entity
import androidx.room.PrimaryKey

/**
 * Persists currently active conductor trip configuration and live onboard headcount.
 */
@Entity(tableName = "active_trip")
data class ActiveTripEntity(
    @PrimaryKey
    val tripRunId: String,
    val busId: String,
    val busRegistration: String,
    val busFleet: String,
    val routeId: String,
    val routeNumber: String,
    val routeName: String,
    val direction: String,
    val currentOccupancy: Int,
    val totalCapacity: Int,
    val startedAt: Long,
    val isActive: Boolean = true
)

