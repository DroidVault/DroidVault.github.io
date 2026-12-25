// SPDX-License-Identifier: GPL-2.0-or-later
// Copyright (C) 2026 Abhishek Sengar

import androidx.activity.compose.LocalActivity
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.PhoneAndroid
import androidx.compose.material.icons.filled.ScreenRotation
import androidx.compose.material.icons.filled.TouchApp
import androidx.compose.material3.Card
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch

enum class Page(val title: String, val icon: ImageVector, val content: @Composable () -> Unit) {
    Touch("Touch", Icons.Default.TouchApp, { TouchPage() }),
    Motion("Motion", Icons.Default.ScreenRotation, { MotionPage() }),
    Phone("Phone", Icons.Default.PhoneAndroid, { PhonePage() }),
}

@Composable
fun App() {
    val context = LocalContext.current
    val requestedPage = LocalActivity.current?.intent.requestedPage()
    val pager = rememberPagerState(initialPage = requestedPage.ordinal) { Page.entries.size }
    val scope = rememberCoroutineScope()

    LaunchedEffect(Unit) { publishLauncherShortcuts(context) }

    Scaffold(
        bottomBar = {
            NavigationBar {
                Page.entries.forEach { page ->
                    NavigationBarItem(
                        selected = pager.currentPage == page.ordinal,
                        onClick = { scope.launch { pager.animateScrollToPage(page.ordinal) } },
                        icon = { Icon(page.icon, contentDescription = null) },
                        label = { Text(page.title) },
                    )
                }
            }
        },
    ) { padding ->
        HorizontalPager(pager, Modifier.padding(padding)) { index -> Page.entries[index].content() }
    }
}

@Composable
fun DemoList(content: @Composable ColumnScope.() -> Unit) {
    Column(
        modifier = Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
        content = content,
    )
}

@Composable
fun DemoCard(title: String, hint: String, content: @Composable ColumnScope.() -> Unit) {
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(title, style = MaterialTheme.typography.titleMedium)
            Text(hint, style = MaterialTheme.typography.bodySmall)
            content()
        }
    }
}
