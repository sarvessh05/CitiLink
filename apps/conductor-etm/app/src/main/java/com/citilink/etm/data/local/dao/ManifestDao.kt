package com.citilink.etm.data.local.dao

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import com.citilink.etm.data.local.entities.ManifestTicketEntity
import kotlinx.coroutines.flow.Flow

@Dao
interface ManifestDao {

    @Query("SELECT * FROM manifest_tickets WHERE allocatedPin = :pin LIMIT 1")
    suspend fun findByPin(pin: String): ManifestTicketEntity?

    @Query("SELECT * FROM manifest_tickets WHERE ticketId = :ticketId LIMIT 1")
    suspend fun findByTicketId(ticketId: String): ManifestTicketEntity?

    @Query("SELECT * FROM manifest_tickets WHERE allocatedPin = :pin AND isBoardedLocally = 0 LIMIT 1")
    suspend fun findUnboardedByPin(pin: String): ManifestTicketEntity?

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertAll(tickets: List<ManifestTicketEntity>)

    @Query("UPDATE manifest_tickets SET isBoardedLocally = 1, boardedAt = :timestamp WHERE ticketId = :ticketId")
    suspend fun markBoardedLocally(ticketId: String, timestamp: Long)

    @Query("SELECT * FROM manifest_tickets ORDER BY isBoardedLocally ASC, fromStopSequence ASC")
    fun getAllManifestFlow(): Flow<List<ManifestTicketEntity>>

    @Query("SELECT COUNT(*) FROM manifest_tickets WHERE isBoardedLocally = 0")
    fun getUnboardedCountFlow(): Flow<Int>

    @Query("SELECT COUNT(*) FROM manifest_tickets WHERE isBoardedLocally = 1")
    fun getBoardedCountFlow(): Flow<Int>

    @Query("DELETE FROM manifest_tickets")
    suspend fun clearManifest()
}

