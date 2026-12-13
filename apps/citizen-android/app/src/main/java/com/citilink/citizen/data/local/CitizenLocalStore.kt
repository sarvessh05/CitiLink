package com.citilink.citizen.data.local

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import com.citilink.citizen.ui.screens.BookedTicketResult

data class CachedPass(
    val passNumber: String,
    val studentName: String,
    val institution: String,
    val passType: String,
    val status: String,
    val validUntil: String,
    val discountPercent: Int = 50
)

data class FavoriteCommute(
    val id: String,
    val name: String,
    val fromStop: String,
    val toStop: String,
    val routeNumber: String,
    val fare: Int,
    val isSpiritualHotpick: Boolean = false
)

class CitizenLocalStore(context: Context) : SQLiteOpenHelper(context, DATABASE_NAME, null, DATABASE_VERSION) {

    companion object {
        const val DATABASE_NAME = "citilink_citizen.db"
        const val DATABASE_VERSION = 1

        @Volatile
        private var instance: CitizenLocalStore? = null

        fun getInstance(context: Context): CitizenLocalStore {
            return instance ?: synchronized(this) {
                instance ?: CitizenLocalStore(context.applicationContext).also { instance = it }
            }
        }
    }

    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL(
            """
            CREATE TABLE IF NOT EXISTS cached_tickets (
                id TEXT PRIMARY KEY,
                pin TEXT NOT NULL,
                route_number TEXT NOT NULL,
                from_stop TEXT NOT NULL,
                to_stop TEXT NOT NULL,
                passenger_count INTEGER NOT NULL,
                is_senior INTEGER NOT NULL,
                fare_paid INTEGER NOT NULL,
                payment_mode TEXT NOT NULL,
                created_at TEXT NOT NULL,
                is_active INTEGER NOT NULL
            )
            """.trimIndent()
        )

        db.execSQL(
            """
            CREATE TABLE IF NOT EXISTS cached_passes (
                pass_number TEXT PRIMARY KEY,
                student_name TEXT NOT NULL,
                institution TEXT NOT NULL,
                pass_type TEXT NOT NULL,
                status TEXT NOT NULL,
                valid_until TEXT NOT NULL,
                discount_percent INTEGER NOT NULL
            )
            """.trimIndent()
        )

        db.execSQL(
            """
            CREATE TABLE IF NOT EXISTS favorite_commutes (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                from_stop TEXT NOT NULL,
                to_stop TEXT NOT NULL,
                route_number TEXT NOT NULL,
                fare INTEGER NOT NULL,
                is_spiritual INTEGER NOT NULL
            )
            """.trimIndent()
        )

        // Seed default Nashik everyday commutes
        db.execSQL(
            """
            INSERT OR IGNORE INTO favorite_commutes (id, name, from_stop, to_stop, route_number, fare, is_spiritual)
            VALUES 
                ('fav_kthm', 'College Commute', 'CBS West Stand 3', 'K.T.H.M. College (Gangapur Rd)', 'Route 12', 10, 0),
                ('fav_midc', 'Workplace Commute', 'CBS Takkar Bazaar', 'Ambad MIDC Industrial Area', 'Route 201 Express', 25, 0),
                ('fav_stn', 'Train Shuttle', 'CBS Central Bus Stand', 'Nashik Road Railway Station', 'Route 101 Shuttle', 15, 0),
                ('hot_trimbak', 'Trimbakeshwar Jyotirlinga', 'CBS Central Stand 1', 'Trimbakeshwar Temple Stand', 'Route 166 Express', 35, 1),
                ('hot_ramkund', 'Panchavati Heritage Loop', 'CBS Central Bus Stand', 'Ramkund Godavari Ghat', 'Route 12 Heritage', 10, 1)
            """.trimIndent()
        )
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) {
        db.execSQL("DROP TABLE IF EXISTS cached_tickets")
        db.execSQL("DROP TABLE IF EXISTS cached_passes")
        db.execSQL("DROP TABLE IF EXISTS favorite_commutes")
        onCreate(db)
    }

    fun saveActiveTicket(ticket: BookedTicketResult) {
        val db = writableDatabase
        val values = ContentValues().apply {
            put("id", "tk_${System.currentTimeMillis()}")
            put("pin", ticket.pin)
            put("route_number", ticket.routeNumber)
            put("from_stop", ticket.fromStop)
            put("to_stop", ticket.toStop)
            put("passenger_count", ticket.passengerCount)
            put("is_senior", if (ticket.isSeniorCitizen) 1 else 0)
            put("fare_paid", ticket.farePaid)
            put("payment_mode", ticket.paymentMode)
            put("created_at", System.currentTimeMillis().toString())
            put("is_active", 1)
        }
        db.insertWithOnConflict("cached_tickets", null, values, SQLiteDatabase.CONFLICT_REPLACE)
    }

    fun getActiveTicket(): BookedTicketResult? {
        val db = readableDatabase
        val cursor = db.rawQuery("SELECT * FROM cached_tickets WHERE is_active = 1 ORDER BY created_at DESC LIMIT 1", null)
        cursor.use {
            if (it.moveToFirst()) {
                return BookedTicketResult(
                    pin = it.getString(it.getColumnIndexOrThrow("pin")),
                    routeNumber = it.getString(it.getColumnIndexOrThrow("route_number")),
                    fromStop = it.getString(it.getColumnIndexOrThrow("from_stop")),
                    toStop = it.getString(it.getColumnIndexOrThrow("to_stop")),
                    passengerCount = it.getInt(it.getColumnIndexOrThrow("passenger_count")),
                    isSeniorCitizen = it.getInt(it.getColumnIndexOrThrow("is_senior")) == 1,
                    farePaid = it.getInt(it.getColumnIndexOrThrow("fare_paid")),
                    paymentMode = it.getString(it.getColumnIndexOrThrow("payment_mode"))
                )
            }
        }
        return null
    }

    fun savePass(pass: CachedPass) {
        val db = writableDatabase
        val values = ContentValues().apply {
            put("pass_number", pass.passNumber)
            put("student_name", pass.studentName)
            put("institution", pass.institution)
            put("pass_type", pass.passType)
            put("status", pass.status)
            put("valid_until", pass.validUntil)
            put("discount_percent", pass.discountPercent)
        }
        db.insertWithOnConflict("cached_passes", null, values, SQLiteDatabase.CONFLICT_REPLACE)
    }

    fun getActivePass(): CachedPass? {
        val db = readableDatabase
        val cursor = db.rawQuery("SELECT * FROM cached_passes LIMIT 1", null)
        cursor.use {
            if (it.moveToFirst()) {
                return CachedPass(
                    passNumber = it.getString(it.getColumnIndexOrThrow("pass_number")),
                    studentName = it.getString(it.getColumnIndexOrThrow("student_name")),
                    institution = it.getString(it.getColumnIndexOrThrow("institution")),
                    passType = it.getString(it.getColumnIndexOrThrow("pass_type")),
                    status = it.getString(it.getColumnIndexOrThrow("status")),
                    validUntil = it.getString(it.getColumnIndexOrThrow("valid_until")),
                    discountPercent = it.getInt(it.getColumnIndexOrThrow("discount_percent"))
                )
            }
        }
        return null
    }

    fun getFavorites(spiritualOnly: Boolean = false): List<FavoriteCommute> {
        val db = readableDatabase
        val query = if (spiritualOnly) {
            "SELECT * FROM favorite_commutes WHERE is_spiritual = 1"
        } else {
            "SELECT * FROM favorite_commutes WHERE is_spiritual = 0"
        }
        val cursor = db.rawQuery(query, null)
        val list = mutableListOf<FavoriteCommute>()
        cursor.use {
            while (it.moveToNext()) {
                list.add(
                    FavoriteCommute(
                        id = it.getString(it.getColumnIndexOrThrow("id")),
                        name = it.getString(it.getColumnIndexOrThrow("name")),
                        fromStop = it.getString(it.getColumnIndexOrThrow("from_stop")),
                        toStop = it.getString(it.getColumnIndexOrThrow("to_stop")),
                        routeNumber = it.getString(it.getColumnIndexOrThrow("route_number")),
                        fare = it.getInt(it.getColumnIndexOrThrow("fare")),
                        isSpiritualHotpick = it.getInt(it.getColumnIndexOrThrow("is_spiritual")) == 1
                    )
                )
            }
        }
        return list
    }
}
