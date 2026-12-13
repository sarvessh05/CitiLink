package com.citilink.etm.data.local.dao

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import com.citilink.etm.data.local.entities.ActiveTripEntity
import kotlinx.coroutines.flow.Flow

@Dao
interface ActiveTripDao {

    @Query("SELECT * FROM active_trip WHERE isActive = 1 LIMIT 1")
    suspend fun getActiveTrip(): ActiveTripEntity?

    @Query("SELECT * FROM active_trip WHERE isActive = 1 LIMIT 1")
    fun getActiveTripFlow(): Flow<ActiveTripEntity?>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun setActiveTrip(trip: ActiveTripEntity)

    @Query("UPDATE active_trip SET currentOccupancy = :newOccupancy WHERE tripRunId = :tripRunId")
    suspend fun updateOccupancy(tripRunId: String, newOccupancy: Int)

    @Query("UPDATE active_trip SET isActive = 0")
    suspend fun endTrip()

    @Query("DELETE FROM active_trip")
    suspend fun clear()
}

