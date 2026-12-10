from pathlib import Path

ROOT = Path("app/src/main/java/id/assifa/app")

def replace_once(path, old, new):
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{path}: expected one patch anchor, found {count}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

(ROOT / "IncomingReplyGate.kt").write_text(r'''package id.assifa.app

import android.content.Context
import java.security.MessageDigest

/** Shared short-lived claim so the two Android services cannot answer one message twice. */
object IncomingReplyGate {
    private const val PREFS = "assifa_incoming_reply_gate"
    private const val WINDOW_MS = 10_000L
    private val lock = Any()

    private fun key(sender: String, message: String): String {
        val raw = sender.trim().lowercase() + "\u0000" + Engine.stripFmt(message).trim().lowercase()
        val digest = MessageDigest.getInstance("SHA-256").digest(raw.toByteArray(Charsets.UTF_8))
        return digest.joinToString("") { "%02x".format(it) }
    }

    /** Returns a claim token, or null if the other service already claimed this message. */
    fun claim(context: Context, sender: String, message: String): Long? = synchronized(lock) {
        if (sender.isBlank() || message.isBlank()) return@synchronized null
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val k = key(sender, message)
        val now = System.currentTimeMillis()
        val previous = prefs.getLong(k, 0L)
        if (previous > 0L && now - previous in 0L until WINDOW_MS) return@synchronized null
        if (previous > 0L && now < previous) return@synchronized null
        if (!prefs.edit().putLong(k, now).commit()) return@synchronized null
        now
    }

    /** Release only this attempt's claim after a failed send. */
    fun release(context: Context, sender: String, message: String, token: Long) = synchronized(lock) {
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val k = key(sender, message)
        if (prefs.getLong(k, 0L) == token) prefs.edit().remove(k).commit()
    }
}
''', encoding="utf-8")

listener = ROOT / "AssifaListenerService.kt"
replace_once(listener, '''        val result = Engine.decide(text, isNew) ?: return
        if (result.auto && now - (lastAutoAt[sender] ?: 0L) < AUTO_COOLDOWN_MS) return

        val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
''', '''        val result = Engine.decide(text, isNew) ?: return
        if (result.auto && now - (lastAutoAt[sender] ?: 0L) < AUTO_COOLDOWN_MS) return
        // Shared with the accessibility service: only one service may claim this message.
        val gateToken = IncomingReplyGate.claim(this, sender, text) ?: return

        val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
''')
replace_once(listener, '''        handler.postDelayed({
            try {
                if (sendReply(action, result.text)) {
                    val sentAt = System.currentTimeMillis()
''', '''        handler.postDelayed({
            var sent = false
            try {
                if (sendReply(action, result.text)) {
                    sent = true
                    val sentAt = System.currentTimeMillis()
''')
replace_once(listener, '''            } finally {
                pendingReplyAt.remove(sender)
                if (wl.isHeld) wl.release()
            }
        }, result.delayMs.coerceAtLeast(0L))
''', '''            } finally {
                if (!sent) IncomingReplyGate.release(this, sender, text, gateToken)
                pendingReplyAt.remove(sender)
                if (wl.isHeld) wl.release()
            }
        }, result.delayMs.coerceAtLeast(0L))
''')

access = ROOT / "ChatAccessibilityService.kt"
replace_once(access, '''        val result = Engine.decide(text, isNew) ?: return
        lastHandledAt = now
        Log.d(TAG, "Pesan baru terdeteksi (0 karakter); aturan dipilih")
        main.postDelayed({ sendIntoOpenChat(result.text) }, result.delayMs.coerceAtLeast(350L))
''', '''        val result = Engine.decide(text, isNew) ?: return
        // The notification listener uses the same gate, closing the cross-service race.
        val gateToken = IncomingReplyGate.claim(this, title, text) ?: return
        lastHandledAt = now
        Log.d(TAG, "Pesan baru terdeteksi (0 karakter); aturan dipilih")
        main.postDelayed({
            val sent = sendIntoOpenChat(result.text, title, text)
            if (!sent) IncomingReplyGate.release(this, title, text, gateToken)
        }, result.delayMs.coerceAtLeast(350L))
''')
old = '''    private fun sendIntoOpenChat(message: String) {
        val root = rootInActiveWindow ?: return
        val nodes = ArrayList<AccessibilityNodeInfo>(); collect(root, nodes)
        val input = nodes.firstOrNull { it.isVisibleToUser && it.isEditable } ?: return
        val args = Bundle().apply { putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, message) }
        if (!input.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)) return
        main.postDelayed({
            val fresh = rootInActiveWindow ?: return@postDelayed
            val all = ArrayList<AccessibilityNodeInfo>(); collect(fresh, all)
            val send = all.firstOrNull {
                val id = it.viewIdResourceName.orEmpty().lowercase()
                val desc = it.contentDescription?.toString()?.lowercase().orEmpty()
                it.isVisibleToUser && (id.endsWith("send") || id.contains("send_button") || desc in listOf("send", "kirim"))
            }
            if (send?.performAction(AccessibilityNodeInfo.ACTION_CLICK) == true) Log.d(TAG, "Balasan terkirim melalui tombol kirim")
            else Log.w(TAG, "Tombol kirim tidak ditemukan; balasan tidak dikirim")
        }, 350L)
    }
'''
new = '''    private fun sendIntoOpenChat(message: String, expectedChat: String, expectedIncoming: String): Boolean {
        val root = rootInActiveWindow ?: return false
        if (readChatTitle(root).orEmpty().trim() != expectedChat.trim()) return false
        val latest = readLatestMessage(root) ?: return false
        if (latest.second || latest.first.trim() != expectedIncoming.trim()) return false
        val nodes = ArrayList<AccessibilityNodeInfo>(); collect(root, nodes)
        val input = nodes.firstOrNull { it.isVisibleToUser && it.isEditable } ?: return false
        val args = Bundle().apply { putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, message) }
        if (!input.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)) return false
        main.postDelayed({
            val fresh = rootInActiveWindow ?: return@postDelayed
            // Re-check destination and incoming message immediately before tapping Send.
            if (readChatTitle(fresh).orEmpty().trim() != expectedChat.trim()) {
                Log.w(TAG, "Balasan dibatalkan: percakapan sudah berubah")
                return@postDelayed
            }
            val freshLatest = readLatestMessage(fresh)
            if (freshLatest == null || freshLatest.second || freshLatest.first.trim() != expectedIncoming.trim()) {
                Log.w(TAG, "Balasan dibatalkan: pesan terakhir sudah berubah")
                return@postDelayed
            }
            val all = ArrayList<AccessibilityNodeInfo>(); collect(fresh, all)
            val freshInput = all.firstOrNull { it.isVisibleToUser && it.isEditable } ?: return@postDelayed
            if (freshInput.text?.toString() != message) {
                Log.w(TAG, "Balasan dibatalkan: isi kolom pesan berubah")
                return@postDelayed
            }
            val send = all.firstOrNull {
                val id = it.viewIdResourceName.orEmpty().lowercase()
                val desc = it.contentDescription?.toString()?.lowercase().orEmpty()
                it.isVisibleToUser && (id.endsWith("send") || id.contains("send_button") || desc in listOf("send", "kirim"))
            }
            if (send?.performAction(AccessibilityNodeInfo.ACTION_CLICK) == true) Log.d(TAG, "Balasan terkirim melalui tombol kirim")
            else Log.w(TAG, "Tombol kirim tidak ditemukan; balasan tidak dikirim")
        }, 350L)
        return true
    }
'''
replace_once(access, old, new)
print("Message safety patch applied.")
