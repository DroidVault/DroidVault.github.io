// SPDX-License-Identifier: GPL-2.0-or-later
// Copyright (C) 2026 Abhishek Sengar

import android.content.Context
import android.content.Intent
import androidx.core.content.pm.ShortcutInfoCompat
import androidx.core.content.pm.ShortcutManagerCompat
import androidx.core.graphics.drawable.IconCompat

private const val REQUESTED_PAGE = "requested_page"

fun Intent?.requestedPage(): Page =
    Page.entries.find { it.name == this?.getStringExtra(REQUESTED_PAGE) } ?: Page.Touch

fun openPageIntent(context: Context, page: Page): Intent =
    checkNotNull(context.packageManager.getLaunchIntentForPackage(context.packageName))
        .addFlags(Intent.FLAG_ACTIVITY_CLEAR_TASK)
        .putExtra(REQUESTED_PAGE, page.name)

fun publishLauncherShortcuts(context: Context) {
    val shortcuts = Page.entries.map { page ->
        ShortcutInfoCompat.Builder(context, page.name)
            .setShortLabel(page.title)
            .setIcon(IconCompat.createWithResource(context, R.mipmap.ic_launcher))
            .setIntent(openPageIntent(context, page))
            .build()
    }
    ShortcutManagerCompat.setDynamicShortcuts(context, shortcuts)
}
