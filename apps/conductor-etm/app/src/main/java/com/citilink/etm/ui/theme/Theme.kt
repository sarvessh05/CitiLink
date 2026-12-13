package com.citilink.etm.ui.theme

import android.app.Activity
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.SideEffect
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.LocalView
import androidx.core.view.WindowCompat

private val PosColorScheme = darkColorScheme(
    primary = PosGreen,
    onPrimary = PosBackground,
    primaryContainer = PosGreenDim,
    onPrimaryContainer = PosGreen,
    secondary = PosBlue,
    onSecondary = PosBackground,
    secondaryContainer = PosBlueDim,
    onSecondaryContainer = PosBlue,
    tertiary = PosAmber,
    onTertiary = PosBackground,
    tertiaryContainer = PosAmberDim,
    onTertiaryContainer = PosAmber,
    background = PosBackground,
    onBackground = PosTextPrimary,
    surface = PosSurface,
    onSurface = PosTextPrimary,
    surfaceVariant = PosCard,
    onSurfaceVariant = PosTextSecondary,
    error = PosRed,
    onError = PosBackground,
    errorContainer = PosRedDim,
    onErrorContainer = PosRed
)

@Composable
fun CitiLinkEtmTheme(content: @Composable () -> Unit) {
    val view = LocalView.current
    if (!view.isInEditMode) {
        SideEffect {
            val window = (view.context as Activity).window
            window.statusBarColor = PosBackground.toArgb()
            window.navigationBarColor = PosBackground.toArgb()
            WindowCompat.getInsetsController(window, view).isAppearanceLightStatusBars = false
        }
    }

    MaterialTheme(
        colorScheme = PosColorScheme,
        typography = Typography,
        content = content
    )
}

