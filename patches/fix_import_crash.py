from pathlib import Path

def replace_once(path, old, new):
    p = Path(path)
    s = p.read_text()
    count = s.count(old)
    if count != 1:
        raise SystemExit(f"{path}: expected one target block, found {count}")
    p.write_text(s.replace(old, new))

replace_once(
    "app/src/main/java/id/assifa/app/ScheduleAlarm.kt",
    """        state.slots.forEachIndexed { day, rows ->
            rows.forEach { slot ->
                manager.cancel(pendingIntent(app, day, slot.id, PendingIntent.FLAG_NO_CREATE))
            }
        }
""",
    """        state.slots.forEachIndexed { day, rows ->
            rows.forEach { slot ->
                // FLAG_NO_CREATE legitimately returns null when this slot has
                // never had an alarm. Only cancel an existing PendingIntent.
                pendingIntent(app, day, slot.id, PendingIntent.FLAG_NO_CREATE)
                    ?.let { existing -> manager.cancel(existing) }
            }
        }
"""
)
replace_once(
    "app/src/main/java/id/assifa/app/ScheduleAlarm.kt",
    """                val pi = pendingIntent(app, day, slot.id, PendingIntent.FLAG_UPDATE_CURRENT)
                try {
""",
    """                val pi = pendingIntent(app, day, slot.id, PendingIntent.FLAG_UPDATE_CURRENT)
                    ?: return@forEach
                try {
"""
)
replace_once(
    "app/src/main/java/id/assifa/app/ScheduleAlarm.kt",
    """    ): PendingIntent {
""",
    """    ): PendingIntent? {
"""
)
replace_once(
    "app/src/main/java/id/assifa/app/MainActivity.kt",
    """    private fun doImport(uri: Uri) {
        try {
            val text = contentResolver.openInputStream(uri)?.use { it.readBytes().toString(Charsets.UTF_8) }
            val parsed = if (text == null) null else Csv.import(text)
            if (parsed == null) toast("Berkas ini bukan CSV cadangan yang dikenali") else pending = parsed
        } catch (e: Exception) {
            toast("Gagal membaca berkas")
        }
    }
""",
    """    private fun doImport(uri: Uri) {
        try {
            // Bound memory use when a wrong or unexpectedly large file is selected.
            val maxBytes = 16L * 1024L * 1024L
            val text = contentResolver.openInputStream(uri)?.use { input ->
                val out = java.io.ByteArrayOutputStream()
                val buffer = ByteArray(8192)
                var total = 0L
                while (true) {
                    val count = input.read(buffer)
                    if (count < 0) break
                    total += count
                    if (total > maxBytes) throw IllegalArgumentException("Berkas terlalu besar")
                    out.write(buffer, 0, count)
                }
                out.toByteArray().toString(Charsets.UTF_8)
            }
            val parsed = if (text.isNullOrBlank()) null else Csv.import(text)
            if (parsed == null) {
                toast("Berkas ini bukan CSV cadangan yang dikenali")
            } else {
                pending = parsed
            }
        } catch (e: Exception) {
            toast("Gagal membaca berkas. Pastikan berkas CSV cadangan Assifa valid.")
        }
    }
"""
)
print("Import crash guards applied.")
