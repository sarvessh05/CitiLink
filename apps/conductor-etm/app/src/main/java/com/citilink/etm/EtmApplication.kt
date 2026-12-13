package com.citilink.etm

import android.app.Application
import com.citilink.etm.data.sync.OfflineSyncWorker

class EtmApplication : Application() {

    override fun onCreate() {
        super.onCreate()
        // Schedule periodic background synchronization for offline queuing
        OfflineSyncWorker.schedulePeriodicSync(this)
    }
}

