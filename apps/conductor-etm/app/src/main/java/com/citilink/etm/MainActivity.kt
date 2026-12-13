package com.citilink.etm

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.Surface
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import com.citilink.etm.data.repository.EtmRepository
import com.citilink.etm.ui.screens.EtmMainScreen
import com.citilink.etm.ui.screens.LoginScreen
import com.citilink.etm.ui.screens.SettingsScreen
import com.citilink.etm.ui.screens.TripSetupScreen
import com.citilink.etm.ui.theme.CitiLinkEtmTheme
import com.citilink.etm.ui.theme.PosBackground

class MainActivity : ComponentActivity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            CitiLinkEtmTheme {
                Surface(
                    modifier = Modifier.fillMaxSize(),
                    color = PosBackground
                ) {
                    val repository = remember { EtmRepository(applicationContext) }
                    EtmNavigation(repository = repository)
                }
            }
        }
    }
}

@Composable
fun EtmNavigation(repository: EtmRepository) {
    val navController = rememberNavController()

    NavHost(navController = navController, startDestination = "login") {
        composable("login") {
            LoginScreen(
                repository = repository,
                onLoginSuccess = { navController.navigate("setup") },
                onOpenSettings = { navController.navigate("settings") }
            )
        }

        composable("setup") {
            TripSetupScreen(
                repository = repository,
                onTripStarted = { navController.navigate("main") },
                onOpenSettings = { navController.navigate("settings") }
            )
        }

        composable("main") {
            EtmMainScreen(
                repository = repository,
                onOpenSettings = { navController.navigate("settings") }
            )
        }

        composable("settings") {
            SettingsScreen(
                repository = repository,
                onBack = { navController.popBackStack() },
                onLogout = {
                    navController.navigate("login") {
                        popUpTo("login") { inclusive = true }
                    }
                }
            )
        }
    }
}

