from pathlib import Path

models = Path("app/src/main/java/id/assifa/app/Models.kt")
s = models.read_text()
needle = """    private fun update(f: (AppState) -> AppState) {
        val n = f(state)
        state = n
        save(n)
    }
"""
replacement = """    private fun update(f: (AppState) -> AppState) {
        val n = f(state)
        state = n
        save(n)
        // Keep one-shot alarms synchronized with the persisted schedule rows.
        ctx?.let { ScheduleAlarmManager.sync(it, n) }
    }
"""
if needle not in s:
    raise SystemExit("Repo.update anchor not found")
if "ScheduleAlarmManager.sync(it, n)" not in s:
    s = s.replace(needle, replacement)
init_anchor = """        state = load()
"""
init_replacement = """        state = load()
        ScheduleAlarmManager.sync(ctx!!, state)
"""
if "ScheduleAlarmManager.sync(ctx!!, state)" not in s:
    if init_anchor not in s:
        raise SystemExit("Repo.init anchor not found")
    s = s.replace(init_anchor, init_replacement, 1)
models.write_text(s)

manifest = Path("app/src/main/AndroidManifest.xml")
m = manifest.read_text()
if 'android.permission.SCHEDULE_EXACT_ALARM' not in m:
    m = m.replace(
        '<uses-permission android:name="android.permission.WAKE_LOCK" />',
        '<uses-permission android:name="android.permission.WAKE_LOCK" />\n    <uses-permission android:name="android.permission.SCHEDULE_EXACT_ALARM" />\n    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />'
    )
receiver = """
        <receiver
            android:name=".ScheduleAlarmReceiver"
            android:enabled="true"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
                <action android:name="android.app.action.SCHEDULE_EXACT_ALARM_PERMISSION_STATE_CHANGED" />
            </intent-filter>
        </receiver>
"""
if ".ScheduleAlarmReceiver" not in m:
    m = m.replace("    </application>", receiver + "    </application>")
manifest.write_text(m)

settings = Path("app/src/main/java/id/assifa/app/ScreensB.kt")
u = settings.read_text()
anchor = """        item {
            Section("Pengaturan baterai") {
"""
section = """        item {
            val alarmManager = ctx.getSystemService(android.content.Context.ALARM_SERVICE) as android.app.AlarmManager
            val exactAllowed = android.os.Build.VERSION.SDK_INT < 31 || alarmManager.canScheduleExactAlarms()
            Section("Otomatis mematikan jadwal") {
                T(
                    if (exactAllowed)
                        "Izin alarm tepat sudah aktif. Setiap saklar jam akan otomatis OFF saat waktu jadwalnya tiba."
                    else
                        "Agar saklar jadwal otomatis OFF tepat pada waktunya, aktifkan izin Alarm dan pengingat tepat di pengaturan Android.",
                    16, P.dim
                )
                if (!exactAllowed) {
                    Spacer(Modifier.height(8.dp))
                    Button(
                        onClick = {
                            try {
                                ctx.startActivity(
                                    android.content.Intent(
                                        android.provider.Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM,
                                        android.net.Uri.parse("package:" + ctx.packageName)
                                    ).addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)
                                )
                            } catch (_: Exception) {
                                ctx.startActivity(
                                    android.content.Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                                        android.net.Uri.parse("package:" + ctx.packageName))
                                        .addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK)
                                )
                            }
                        },
                        colors = ButtonDefaults.buttonColors(containerColor = P.accent)
                    ) { T("Aktifkan izin alarm tepat", 17, Color.White) }
                }
            }
        }

        item {
            Section("Pengaturan baterai") {
"""
if 'Section("Otomatis mematikan jadwal")' not in u:
    if anchor not in u:
        raise SystemExit("Settings insertion anchor not found")
    u = u.replace(anchor, section, 1)
settings.write_text(u)

alarm = Path("app/src/main/java/id/assifa/app/ScheduleAlarm.kt")
alarm.write_text(r'''package id.assifa.app

import android.app.AlarmManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.Build
import java.util.Calendar

/**
 * Every enabled time row is a one-shot alarm. When it fires, only that row is
 * switched off in the repository; it is not re-armed for the following week.
 */
object ScheduleAlarmManager {
    private const val ACTION_FIRE = "id.assifa.app.action.FIRE_SCHEDULE_SLOT"

    fun sync(context: Context, state: AppState) {
        val app = context.applicationContext
        val manager = app.getSystemService(Context.ALARM_SERVICE) as AlarmManager

        // Cancel stale alarms first (deleted, disabled, or edited rows).
        state.slots.forEachIndexed { day, rows ->
            rows.forEach { slot ->
                manager.cancel(pendingIntent(app, day, slot.id, PendingIntent.FLAG_NO_CREATE))
            }
        }

        val now = System.currentTimeMillis()
        state.slots.forEachIndexed { day, rows ->
            rows.filter { it.enabled }.forEach { slot ->
                val triggerAt = nextOccurrence(day, slot.hour, slot.minute, now)
                val pi = pendingIntent(app, day, slot.id, PendingIntent.FLAG_UPDATE_CURRENT)
                try {
                    if (Build.VERSION.SDK_INT >= 31 && !manager.canScheduleExactAlarms()) {
                        // Android may defer this fallback. The settings screen offers
                        // the special access needed for exact, on-time execution.
                        manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, triggerAt, pi)
                    } else {
                        manager.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, triggerAt, pi)
                    }
                } catch (_: SecurityException) {
                    manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, triggerAt, pi)
                }
            }
        }
    }

    private fun nextOccurrence(dayIndex: Int, hour: Int, minute: Int, now: Long): Long {
        val cal = Calendar.getInstance().apply {
            timeInMillis = now
            set(Calendar.SECOND, 0)
            set(Calendar.MILLISECOND, 0)
            // Calendar: Sunday=1 ... Saturday=7; app: Monday=0 ... Sunday=6.
            val targetDay = if (dayIndex == 6) Calendar.SUNDAY else Calendar.MONDAY + dayIndex
            set(Calendar.DAY_OF_WEEK, targetDay)
            set(Calendar.HOUR_OF_DAY, hour)
            set(Calendar.MINUTE, minute)
            if (timeInMillis <= now) add(Calendar.DAY_OF_YEAR, 7)
        }
        return cal.timeInMillis
    }

    private fun pendingIntent(
        context: Context,
        day: Int,
        slotId: String,
        mode: Int
    ): PendingIntent {
        val requestCode = slotId.hashCode()
        val intent = Intent(context, ScheduleAlarmReceiver::class.java).apply {
            action = ACTION_FIRE
            putExtra("day", day)
            putExtra("slot_id", slotId)
        }
        val flags = mode or if (Build.VERSION.SDK_INT >= 23) PendingIntent.FLAG_IMMUTABLE else 0
        return PendingIntent.getBroadcast(context, requestCode, intent, flags)
    }

    fun rescheduleAfterBoot(context: Context) {
        Repo.init(context.applicationContext)
        sync(context, Repo.state)
    }
}

class ScheduleAlarmReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action == Intent.ACTION_BOOT_COMPLETED ||
            intent.action == AlarmManager.ACTION_SCHEDULE_EXACT_ALARM_PERMISSION_STATE_CHANGED
        ) {
            ScheduleAlarmManager.rescheduleAfterBoot(context)
            return
        }

        if (intent.action != "id.assifa.app.action.FIRE_SCHEDULE_SLOT") return
        val day = intent.getIntExtra("day", -1)
        val slotId = intent.getStringExtra("slot_id") ?: return
        if (day !in 0..6) return

        Repo.init(context.applicationContext)
        val current = Repo.state.slots[day].firstOrNull { it.id == slotId } ?: return
        if (current.enabled) Repo.setSlotEnabled(day, slotId, false)
    }
}
''')
print("Patched schedule one-shot alarms, boot recovery, and exact-alarm settings UI.")
