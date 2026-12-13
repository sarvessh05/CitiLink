package com.citilink.etm.data.remote

import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import java.util.concurrent.TimeUnit

object ApiClient {
    // Default emulator loopback to host PC.
    // When running on physical Android device over Wi-Fi, change this to laptop IP (e.g., "http://192.168.1.15:8000/api/v1/")
    var baseUrl: String = "http://10.0.2.2:8000/api/v1/"
        set(value) {
            field = if (value.endsWith("/")) value else "$value/"
            apiInstance = null // Invalidate cached retrofit instance
        }

    private var apiInstance: CitiLinkEtmApi? = null

    fun getApi(): CitiLinkEtmApi {
        return apiInstance ?: synchronized(this) {
            val logging = HttpLoggingInterceptor().apply {
                level = HttpLoggingInterceptor.Level.BODY
            }

            val okHttpClient = OkHttpClient.Builder()
                .connectTimeout(5, TimeUnit.SECONDS)
                .readTimeout(8, TimeUnit.SECONDS)
                .writeTimeout(8, TimeUnit.SECONDS)
                .addInterceptor(logging)
                .build()

            val retrofit = Retrofit.Builder()
                .baseUrl(baseUrl)
                .client(okHttpClient)
                .addConverterFactory(GsonConverterFactory.create())
                .build()

            val instance = retrofit.create(CitiLinkEtmApi::class.java)
            apiInstance = instance
            instance
        }
    }
}

