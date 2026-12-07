from pathlib import Path

ROOT = Path(".")

def replace(rel, old, new):
    path = ROOT / rel
    source = path.read_text(encoding="utf-8")
    if old not in source:
        raise SystemExit(f"Target text not found in {rel}; refusing partial update")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

replace(
    "app/src/main/java/id/assifa/app/Engine.kt",
    '''                scheduleText(s)?.let { return Result(it, "Jadwal") }
            }

            // 2) aturan''',
    '''                scheduleText(s)?.let { return Result(it, "Jadwal") }
                // Kata pemicu adalah perintah khusus; jangan jatuh ke Diluar Aturan
                // meskipun belum ada jadwal aktif atau pesan Stop yang dapat dikirim.
                return null
            }

            // 2) aturan'''
)

replace(
    "app/src/main/java/id/assifa/app/MainActivity.kt",
    "import androidx.compose.material3.lightColorScheme" + chr(10),
    ""
)
replace(
    "app/src/main/java/id/assifa/app/MainActivity.kt",
    '''    val dark = Repo.state.settings.dark
    CompositionLocalProvider(LocalPal provides (if (dark) DarkPal else LightPal)) {
        MaterialTheme(
            colorScheme = if (dark) darkColorScheme(primary = DarkPal.accent, background = DarkPal.bg, surface = DarkPal.card)
            else lightColorScheme(primary = LightPal.accent, background = LightPal.bg, surface = LightPal.card)
        ) {''',
    '''    CompositionLocalProvider(LocalPal provides DarkPal) {
        MaterialTheme(
            colorScheme = darkColorScheme(primary = DarkPal.accent, background = DarkPal.bg, surface = DarkPal.card)
        ) {'''
)
replace(
    "app/src/main/java/id/assifa/app/MainActivity.kt",
    "            beyondBoundsPageCount = 4,",
    "            beyondBoundsPageCount = 1,"
)

replace(
    "app/src/main/java/id/assifa/app/Models.kt",
    '                dark = so.optBoolean("dark", true),',
    '                dark = true,'
)
replace(
    "app/src/main/java/id/assifa/app/Models.kt",
    'o.put("settings", JSONObject().put("dark", s.settings.dark).put("tone", s.settings.tone)',
    'o.put("settings", JSONObject().put("dark", true).put("tone", s.settings.tone)'
)
replace(
    "app/src/main/java/id/assifa/app/Models.kt",
    'fun setSettings(f: (AppSettings) -> AppSettings) = update { s -> s.copy(settings = f(s.settings)) }',
    'fun setSettings(f: (AppSettings) -> AppSettings) = update { s -> s.copy(settings = f(s.settings).copy(dark = true)) }'
)
replace(
    "app/src/main/java/id/assifa/app/Models.kt",
    'n.copy(tones = s.tones, settings = n.settings.copy(tone = if (okTone) n.settings.tone else 1))',
    'n.copy(tones = s.tones, settings = n.settings.copy(dark = true, tone = if (okTone) n.settings.tone else 1))'
)

replace(
    "app/src/main/java/id/assifa/app/ScreensB.kt",
    '''        item {
            Section("Tampilan") {
                listOf(true to "Mode gelap", false to "Mode terang").forEach { (dark, label) ->
                    Row(
                        Modifier.fillMaxWidth().clickable(role = Role.RadioButton) { Repo.setSettings { it.copy(dark = dark) } },
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        RadioButton(
                            selected = st.dark == dark, onClick = { Repo.setSettings { it.copy(dark = dark) } },
                            colors = RadioButtonDefaults.colors(selectedColor = P.accent, unselectedColor = P.dim)
                        )
                        T(label, 20)
                    }
                }
            }
        }
''',
    '''        item {
            Section("Tampilan") {
                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                    T("Mode gelap", 20, weight = FontWeight.SemiBold)
                    Spacer(Modifier.weight(1f))
                    T("Selalu aktif", 16, Green, FontWeight.SemiBold)
                }
                T("Mode terang telah dihapus agar tampilan tetap konsisten dan nyaman.", 15, P.dim)
            }
        }
'''
)

replace(
    "app/src/main/java/id/assifa/app/AssifaListenerService.kt",
    '''    private val lastReplyAt = HashMap<String, Long>()
    private val lastAutoAt = HashMap<String, Long>()''',
    '''    private val lastReplyAt = HashMap<String, Long>()
    private val pendingReplyAt = HashMap<String, Long>()
    private val lastAutoAt = HashMap<String, Long>()'''
)
replace(
    "app/src/main/java/id/assifa/app/AssifaListenerService.kt",
    '        if (now - (lastReplyAt[sender] ?: 0L) < COOLDOWN_MS) return',
    '''        val lastOrPending = maxOf(lastReplyAt[sender] ?: 0L, pendingReplyAt[sender] ?: 0L)
        if (now - lastOrPending < COOLDOWN_MS) return'''
)
replace(
    "app/src/main/java/id/assifa/app/AssifaListenerService.kt",
    '''        val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
        val wl = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "Assifa:ReplyWakeLock")
        wl.acquire(30000L)
        try {
            Thread.sleep(result.delayMs)   // jeda: 1 detik (Aturan, Jadwal, Stop), 3 detik (Diluar Aturan)
            if (sendReply(action, result.text)) {
                val t = System.currentTimeMillis()
                lastReplyAt[sender] = t
                lastSentKeyAt[sbn.key] = t
                recentSent.add(Engine.stripFmt(result.text) to t)
                if (result.auto) lastAutoAt[sender] = t
                val st = Repo.state.settings
                if (st.toneOn) Sound.play(this, st.tone)
            }
        } finally {
            if (wl.isHeld) wl.release()
        }''',
    '''        val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
        val wl = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "Assifa:ReplyWakeLock")
        wl.acquire(30000L)
        pendingReplyAt[sender] = now
        // Jadwalkan balasan tanpa Thread.sleep agar antrean notifikasi tetap responsif.
        handler.postDelayed({
            try {
                if (sendReply(action, result.text)) {
                    val sentAt = System.currentTimeMillis()
                    lastReplyAt[sender] = sentAt
                    lastSentKeyAt[sbn.key] = sentAt
                    recentSent.add(Engine.stripFmt(result.text) to sentAt)
                    if (result.auto) lastAutoAt[sender] = sentAt
                    val st = Repo.state.settings
                    if (st.toneOn) Sound.play(this, st.tone)
                }
            } catch (e: Exception) {
                Log.w("Assifa", "Gagal mengirim balasan", e)
            } finally {
                pendingReplyAt.remove(sender)
                if (wl.isHeld) wl.release()
            }
        }, result.delayMs.coerceAtLeast(0L))'''
)

print("All requested source updates applied.")
