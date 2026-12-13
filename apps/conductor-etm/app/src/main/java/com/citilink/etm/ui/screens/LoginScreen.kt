package com.citilink.etm.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Badge
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Terminal
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.citilink.etm.data.repository.EtmRepository
import com.citilink.etm.ui.components.EtmKeypad
import com.citilink.etm.ui.theme.PosBackground
import com.citilink.etm.ui.theme.PosCard
import com.citilink.etm.ui.theme.PosCardBorder
import com.citilink.etm.ui.theme.PosGreen
import com.citilink.etm.ui.theme.PosRed
import com.citilink.etm.ui.theme.PosTextPrimary
import com.citilink.etm.ui.theme.PosTextSecondary
import kotlinx.coroutines.launch

/**
 * High-Speed Conductor ETM Login Screen.
 * Accepts Employee ID (e.g. EMP-1204) and 4-digit numeric PIN (7788).
 */
@Composable
fun LoginScreen(
    repository: EtmRepository,
    onLoginSuccess: () -> Unit,
    onOpenSettings: () -> Unit
) {
    val scope = rememberCoroutineScope()
    var employeeId by remember { mutableStateOf("EMP-1204") }
    var pin by remember { mutableStateOf("") }
    var errorMessage by remember { mutableStateOf<String?>(null) }
    var isLoading by remember { mutableStateOf(false) }

    fun doLogin() {
        if (pin.length < 4) {
            errorMessage = "Enter 4-digit PIN"
            return
        }
        isLoading = true
        errorMessage = null
        scope.launch {
            val res = repository.login(employeeId.trim(), pin.trim())
            isLoading = false
            if (res.isSuccess) {
                onLoginSuccess()
            } else {
                errorMessage = res.exceptionOrNull()?.message ?: "Login failed. Check server/network."
            }
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(PosBackground)
            .padding(16.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.SpaceBetween
    ) {
        // Top Header
        Column(
            modifier = Modifier.fillMaxWidth(),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(
                        modifier = Modifier
                            .size(36.dp)
                            .clip(CircleShape)
                            .background(PosGreen.copy(alpha = 0.2f))
                            .border(1.dp, PosGreen, CircleShape),
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(
                            imageVector = Icons.Default.Terminal,
                            contentDescription = "ETM",
                            tint = PosGreen,
                            modifier = Modifier.size(20.dp)
                        )
                    }
                    Spacer(modifier = Modifier.width(8.dp))
                    Column {
                        Text(
                            text = "CITILINK ETM",
                            color = PosTextPrimary,
                            fontSize = 16.sp,
                            fontWeight = FontWeight.ExtraBold,
                            fontFamily = FontFamily.Monospace
                        )
                        Text(
                            text = "NASHIK MUNICIPAL TRANSIT",
                            color = PosTextSecondary,
                            fontSize = 10.sp,
                            fontWeight = FontWeight.Bold
                        )
                    }
                }

                IconButton(onClick = onOpenSettings) {
                    Icon(
                        imageVector = Icons.Default.Settings,
                        contentDescription = "Settings",
                        tint = PosTextSecondary
                    )
                }
            }

            Spacer(modifier = Modifier.height(14.dp))

            // Employee ID Input Card
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(12.dp))
                    .background(PosCard)
                    .border(1.dp, PosCardBorder, RoundedCornerShape(12.dp))
                    .padding(12.dp)
            ) {
                Column {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Icon(Icons.Default.Badge, contentDescription = "ID", tint = PosGreen, modifier = Modifier.size(16.dp))
                            Spacer(modifier = Modifier.width(6.dp))
                            Text(text = "CONDUCTOR ID", color = PosTextSecondary, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                        }

                        TextButton(onClick = { employeeId = "EMP-1204"; pin = "7788" }) {
                            Text(text = "USE DEMO (EMP-1204)", color = PosGreen, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                        }
                    }

                    OutlinedTextField(
                        value = employeeId,
                        onValueChange = { employeeId = it.uppercase() },
                        singleLine = true,
                        colors = OutlinedTextFieldDefaults.colors(
                            focusedBorderColor = PosGreen,
                            unfocusedBorderColor = PosCardBorder,
                            focusedTextColor = PosTextPrimary,
                            unfocusedTextColor = PosTextPrimary
                        ),
                        modifier = Modifier.fillMaxWidth()
                    )
                }
            }

            Spacer(modifier = Modifier.height(10.dp))

            // PIN Display Readout
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(12.dp))
                    .background(Color(0xFF0F1522))
                    .border(1.dp, PosGreen.copy(alpha = 0.5f), RoundedCornerShape(12.dp))
                    .padding(vertical = 12.dp, horizontal = 16.dp),
                contentAlignment = Alignment.Center
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Default.Lock, contentDescription = "PIN", tint = PosGreen, modifier = Modifier.size(16.dp))
                    Spacer(modifier = Modifier.width(10.dp))
                    Text(
                        text = if (pin.isEmpty()) "ENTER 4-DIGIT PIN" else "• ".repeat(pin.length),
                        color = if (pin.isEmpty()) PosTextSecondary else PosGreen,
                        fontSize = 22.sp,
                        fontWeight = FontWeight.Bold,
                        fontFamily = FontFamily.Monospace,
                        letterSpacing = 4.sp
                    )
                }
            }

            if (errorMessage != null) {
                Spacer(modifier = Modifier.height(6.dp))
                Text(
                    text = errorMessage!!,
                    color = PosRed,
                    fontSize = 12.sp,
                    fontWeight = FontWeight.Bold
                )
            }
        }

        // Keypad for PIN Entry
        Column(modifier = Modifier.fillMaxWidth()) {
            if (isLoading) {
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(260.dp),
                    contentAlignment = Alignment.Center
                ) {
                    CircularProgressIndicator(color = PosGreen)
                }
            } else {
                EtmKeypad(
                    onDigitClick = { digit ->
                        if (pin.length < 4) {
                            pin += digit
                            if (pin.length == 4) {
                                doLogin()
                            }
                        }
                    },
                    onClearClick = {
                        pin = ""
                        errorMessage = null
                    },
                    onSubmitClick = {
                        doLogin()
                    }
                )
            }

            Spacer(modifier = Modifier.height(8.dp))
            Text(
                text = "Default Conductor PIN: 7788",
                color = PosTextSecondary,
                fontSize = 11.sp,
                modifier = Modifier.align(Alignment.CenterHorizontally)
            )
        }
    }
}

