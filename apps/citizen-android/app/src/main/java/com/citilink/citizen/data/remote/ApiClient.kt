package com.citilink.citizen.data.remote

import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import java.util.concurrent.TimeUnit

object ApiClient {

    // Default Android Emulator maps 10.0.2.2 to host machine localhost:8000
    private var baseUrl: String = "http://10.0.2.2:8000/"

    private val loggingInterceptor = HttpLoggingInterceptor().apply {
        level = HttpLoggingInterceptor.Level.BODY
    }

    private val okHttpClient = OkHttpClient.Builder()
        .connectTimeout(4, TimeUnit.SECONDS)
        .readTimeout(4, TimeUnit.SECONDS)
        .writeTimeout(4, TimeUnit.SECONDS)
        .addInterceptor(loggingInterceptor)
        .build()

    private var retrofit: Retrofit = buildRetrofit(baseUrl)

    private fun buildRetrofit(url: String): Retrofit {
        return Retrofit.Builder()
            .baseUrl(url)
            .client(okHttpClient)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
    }

    val service: CitiLinkApiService
        get() = retrofit.create(CitiLinkApiService::class.java)

    fun updateBaseUrl(newUrl: String) {
        val sanitized = when {
            newUrl.startsWith("http://") || newUrl.startsWith("https://") -> newUrl
            else -> "http://$newUrl"
        }
        baseUrl = if (sanitized.endsWith("/")) sanitized else "$sanitized/"
        retrofit = buildRetrofit(baseUrl)
    }

    fun setLanIp(ip: String, port: Int = 8000) {
        val cleanIp = ip.trim().removePrefix("http://").removePrefix("https://").substringBefore(":")
        updateBaseUrl("http://$cleanIp:$port/")
    }

    fun getBaseUrl(): String = baseUrl
}
