package com.citilink.etm.data.local

import android.content.Context
import androidx.room.Database
import androidx.room.Room
import androidx.room.RoomDatabase
import com.citilink.etm.data.local.dao.ActiveTripDao
import com.citilink.etm.data.local.dao.LocalBoardingEventDao
import com.citilink.etm.data.local.dao.ManifestDao
import com.citilink.etm.data.local.entities.ActiveTripEntity
import com.citilink.etm.data.local.entities.LocalBoardingEventEntity
import com.citilink.etm.data.local.entities.ManifestTicketEntity

@Database(
    entities = [
        ManifestTicketEntity::class,
        LocalBoardingEventEntity::class,
        ActiveTripEntity::class
    ],
    version = 1,
    exportSchema = false
)
abstract class EtmDatabase : RoomDatabase() {

    abstract fun manifestDao(): ManifestDao
    abstract fun localBoardingEventDao(): LocalBoardingEventDao
    abstract fun activeTripDao(): ActiveTripDao

    companion object {
        @Volatile
        private var INSTANCE: EtmDatabase? = null

        fun getDatabase(context: Context): EtmDatabase {
            return INSTANCE ?: synchronized(this) {
                val instance = Room.databaseBuilder(
                    context.applicationContext,
                    EtmDatabase::class.java,
                    "citilink_etm_offline.db"
                )
                    .fallbackToDestructiveMigration()
                    .build()
                INSTANCE = instance
                instance
            }
        }
    }
}

