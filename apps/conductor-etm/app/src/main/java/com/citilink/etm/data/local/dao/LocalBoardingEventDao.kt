package com.citilink.etm.data.local.dao

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import com.citilink.etm.data.local.entities.LocalBoardingEventEntity
import kotlinx.coroutines.flow.Flow

@Dao
interface LocalBoardingEventDao {

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertEvent(event: LocalBoardingEventEntity)

    @Query("SELECT * FROM local_boarding_events WHERE isSynced = 0 ORDER BY deviceTimestamp ASC")
    suspend fun getPendingEvents(): List<LocalBoardingEventEntity>

    @Query("UPDATE local_boarding_events SET isSynced = 1, syncedAt = :timestamp WHERE clientEventId IN (:ids)")
    suspend fun markEventsSynced(ids: List<String>, timestamp: Long)

    @Query("SELECT COUNT(*) FROM local_boarding_events WHERE isSynced = 0")
    fun getPendingCountFlow(): Flow<Int>

    @Query("SELECT * FROM local_boarding_events ORDER BY deviceTimestamp DESC LIMIT 50")
    fun getRecentEventsFlow(): Flow<List<LocalBoardingEventEntity>>

    @Query("DELETE FROM local_boarding_events WHERE isSynced = 1")
    suspend fun purgeSyncedEvents()
}

