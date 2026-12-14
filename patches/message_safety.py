from pathlib import Path
import re

ROOT = Path("app/src/main/java/id/assifa/app")

def sub_once(path, pattern, replacement, flags=0):
    source = path.read_text(encoding="utf-8")
    updated, count = re.subn(pattern, replacement, source, count=1, flags=flags)
    if count != 1:
        raise SystemExit(f"{path}: expected one matching code section, found {count}")
    path.write_text(updated, encoding="utf-8")

(ROOT / "IncomingReplyGate.kt").write_text(r'''package id.assifa.app

import android.content.Context
import java.security.MessageDigest

/** Persistent short-lived claim shared by both WhatsApp reply services. */
object IncomingReplyGate {
    private const val PREFS = "assifa_incoming_reply_gate"
    private const val WINDOW_MS = 10_000L
    private val lock = Any()

    private fun key(sender: String, message: String): String {
        val raw = sender.trim().lowercase() + "\u0000" + Engine.stripFmt(message).trim().lowercase()
        val digest = MessageDigest.getInstance("SHA-256").digest(raw.toByteArray(Charsets.UTF_8))
        return digest.joinToString("") { "%02x".format(it) }
    }

    fun claim(context: Context, sender: String, message: String): Long? = synchronized(lock) {
        if (sender.isBlank() || message.isBlank()) return@synchronized null
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val k = key(sender, message)
        val now = System.currentTimeMillis()
        val previous = prefs.getLong(k, 0L)
        if (previous > 0L && (now < previous || now - previous < WINDOW_MS)) return@synchronized null
        if (!prefs.edit().putLong(k, now).commit()) return@synchronized null
        now
    }

    fun release(context: Context, sender: String, message: String, token: Long) = synchronized(lock) {
        val prefs = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val k = key(sender, message)
        if (prefs.getLong(k, 0L) == token) prefs.edit().remove(k).commit()
    }
}
''', encoding="utf-8")

listener = ROOT / "AssifaListenerService.kt"
// Hapus cooldown global agar pesan kedua yang berbeda tetap diproses.
sub_once(listener,
    r'        if \(now - lastOrPending < COOLDOWN_MS\) return\n',
    '''        // Pesan baru tetap diproses; duplikasi identik ditangani IncomingReplyGate.
''')
sub_once(listener,
    r'        val result = Engine\.decide\(text, isNew\) \?: return\n        if \(result\.auto && now - \(lastAutoAt\[sender\] \?: 0L\) < AUTO_COOLDOWN_MS\) return\n',
    '''        val result = Engine.decide(text, isNew) ?: return
        // Tidak ada cooldown per pengirim untuk pesan baru di luar aturan.
        val gateToken = IncomingReplyGate.claim(this, sender, text) ?: return
''')
sub_once(listener,
    r'        handler\.postDelayed\(\{\n            try \{\n                if \(sendReply\(action, result\.text\)\) \{',
    '''        handler.postDelayed({
            var sent = false
            try {
                if (sendReply(action, result.text)) {
                    sent = true''')
sub_once(listener,
    r'            \} finally \{\n                pendingReplyAt\.remove\(sender\)',
    '''            } finally {
                if (!sent) IncomingReplyGate.release(this, sender, text, gateToken)
                pendingReplyAt.remove(sender)''')

access = ROOT / "ChatAccessibilityService.kt"
sub_once(access,
    r'        val title = readChatTitle\(root\)\.orEmpty\(\)\.ifBlank \{ "WhatsApp chat aktif" \}',
    '''        val title = readChatTitle(root).orEmpty().trim()
        if (title.isBlank()) return''')
sub_once(access,
    r'        val result = Engine\.decide\(text, isNew\) \?: return\n        lastHandledAt = now\n        Log\.d\(TAG, "Pesan baru terdeteksi \(\$\{text\.length\} karakter\); aturan dipilih"\)\n        main\.postDelayed\(\{ sendIntoOpenChat\(result\.text\) \}, result\.delayMs\.coerceAtLeast\(350L\)\)',
    '''        val result = Engine.decide(text, isNew) ?: return
        val gateToken = IncomingReplyGate.claim(this, title, text) ?: return
        lastHandledAt = now
        Log.d(TAG, "Pesan baru terdeteksi (0 karakter); aturan dipilih")
        main.postDelayed({
            if (!sendIntoOpenChat(result.text, title, text)) {
                IncomingReplyGate.release(this, title, text, gateToken)
            }
        }, result.delayMs.coerceAtLeast(350L))''')

sub_once(access,
    r'    private fun sendIntoOpenChat\(message: String\) \{.*?\n    \}\n\n    override fun onInterrupt',
    '''    private fun sendIntoOpenChat(message: String, expectedChat: String, expectedIncoming: String): Boolean {
        val root = rootInActiveWindow ?: return false
        if (readChatTitle(root).orEmpty().trim() != expectedChat) return false
        val latest = readLatestMessage(root) ?: return false
        if (latest.second || latest.first.trim() != expectedIncoming) return false

        val nodes = ArrayList<AccessibilityNodeInfo>(); collect(root, nodes)
        val input = nodes.firstOrNull { it.isVisibleToUser && it.isEditable } ?: return false
        val args = Bundle().apply {
            putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, message)
        }
        if (!input.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)) return false

        main.postDelayed({
            val fresh = rootInActiveWindow ?: return@postDelayed
            if (readChatTitle(fresh).orEmpty().trim() != expectedChat) {
                Log.w(TAG, "Balasan dibatalkan: percakapan sudah berubah")
                return@postDelayed
            }
            val freshLatest = readLatestMessage(fresh)
            if (freshLatest == null || freshLatest.second || freshLatest.first.trim() != expectedIncoming) {
                Log.w(TAG, "Balasan dibatalkan: pesan terakhir sudah berubah")
                return@postDelayed
            }
            val all = ArrayList<AccessibilityNodeInfo>(); collect(fresh, all)
            val freshInput = all.firstOrNull { it.isVisibleToUser && it.isEditable } ?: return@postDelayed
            if (freshInput.text?.toString() != message) {
                Log.w(TAG, "Balasan dibatalkan: kolom pesan berubah")
                return@postDelayed
            }
            val send = all.firstOrNull {
                val id = it.viewIdResourceName.orEmpty().lowercase()
                val desc = it.contentDescription?.toString()?.lowercase().orEmpty()
                it.isVisibleToUser && (id.endsWith("send") || id.contains("send_button") || desc in listOf("send", "kirim"))
            }
            if (send?.performAction(AccessibilityNodeInfo.ACTION_CLICK) == true) {
                Log.d(TAG, "Balasan terkirim melalui tombol kirim")
            } else {
                Log.w(TAG, "Tombol kirim tidak ditemukan; balasan tidak dikirim")
            }
        }, 350L)
        return true
    }

    override fun onInterrupt''', flags=re.S)

print("PASS: source-specific shared reply gate and pre-send chat/message validation applied")
