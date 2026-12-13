package com.citilink.etm.data.remote

import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.Header
import retrofit2.http.POST
import retrofit2.http.Path

interface CitiLinkEtmApi {

    @POST("auth/conductor/login")
    suspend fun login(
        @Body request: ConductorLoginRequest
    ): Response<ConductorLoginResponse>

    @GET("conductor/setup-data")
    suspend fun getSetupData(
        @Header("Authorization") token: String
    ): Response<ConductorSetupResponse>

    @POST("conductor/trips/start")
    suspend fun startTrip(
        @Header("Authorization") token: String,
        @Body request: TripStartRequest
    ): Response<TripStartResponse>

    @GET("conductor/routes/{route_id}/manifest")
    suspend fun getRouteManifest(
        @Header("Authorization") token: String,
        @Path("route_id") routeId: String
    ): Response<RouteManifestResponse>

    @POST("conductor/trips/board")
    suspend fun boardPassenger(
        @Header("Authorization") token: String,
        @Body request: TripBoardRequest
    ): Response<TripBoardResponse>

    @POST("conductor/tickets/cash")
    suspend fun issueCashTicket(
        @Header("Authorization") token: String,
        @Body request: CashBoardRequest
    ): Response<CashBoardResponse>

    @POST("conductor/upi-qr/generate")
    suspend fun generateUpiQr(
        @Header("Authorization") token: String,
        @Body request: UpiQrGenerateRequest
    ): Response<UpiQrGenerateResponse>

    @GET("conductor/upi-qr/{txn_id}/status")
    suspend fun getUpiStatus(
        @Header("Authorization") token: String,
        @Path("txn_id") txnId: String
    ): Response<UpiStatusResponse>

    @POST("conductor/passes/verify")
    suspend fun verifyTransitPass(
        @Header("Authorization") token: String,
        @Body request: ConductorPassVerifyRequest
    ): Response<ConductorPassVerifyResponse>

    @POST("conductor/sync")
    suspend fun syncOfflineEvents(
        @Header("Authorization") token: String,
        @Body request: OfflineSyncRequest
    ): Response<OfflineSyncResponse>
}

