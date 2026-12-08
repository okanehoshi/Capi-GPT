from pathlib import Path
root = Path(".")
manifest = root / "app/src/main/AndroidManifest.xml"
m = manifest.read_text(encoding="utf-8")
service = '''
        <service
            android:name=".ChatAccessibilityService"
            android:exported="true"
            android:label="Assifa pembaca pesan WhatsApp"
            android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE">
            <intent-filter><action android:name="android.accessibilityservice.AccessibilityService" /></intent-filter>
            <meta-data android:name="android.accessibilityservice" android:resource="@xml/assifa_accessibility_service" />
        </service>
'''
if ".ChatAccessibilityService" not in m:
    m = m.replace("    </application>", service + "    </application>")
manifest.write_text(m, encoding="utf-8")
xml_dir = root / "app/src/main/res/xml"
xml_dir.mkdir(parents=True, exist_ok=True)
(xml_dir / "assifa_accessibility_service.xml").write_text('''<?xml version="1.0" encoding="utf-8"?>
<accessibility-service xmlns:android="http://schemas.android.com/apk/res/android"
    android:accessibilityEventTypes="typeWindowStateChanged|typeWindowContentChanged|typeViewScrolled|typeViewTextChanged|typeViewTextSelectionChanged"
    android:accessibilityFeedbackType="feedbackGeneric"
    android:notificationTimeout="100"
    android:canRetrieveWindowContent="true"
    android:accessibilityFlags="flagReportViewIds|flagRetrieveInteractiveWindows"
    android:packageNames="com.whatsapp.w4b"
    android:description="@string/app_name" />
''', encoding="utf-8")

p = root / "app/src/main/java/id/assifa/app/ScreensA.kt"
s = p.read_text(encoding="utf-8")
for imp, anchor in [
    ("import android.content.ContentValues", "import android.content.Context"),
    ("import android.net.Uri", "import android.content.ContentValues"),
    ("import android.provider.MediaStore", "import android.net.Uri"),
    ("import android.provider.Settings", "import android.provider.MediaStore")
]:
    if imp not in s: s = s.replace(anchor, anchor + "\n" + imp)
old = '''                val dir = File(context.filesDir, "welcome-media").apply { mkdirs() }
                val mime = context.contentResolver.getType(uri).orEmpty()
                val ext = when (mime) { "image/png" -> "png"; "image/webp" -> "webp"; "image/gif" -> "gif"; else -> "jpg" }
                val target = File(dir, "welcome_image.$ext")
                context.contentResolver.openInputStream(uri)?.use { input -> target.outputStream().use { output -> input.copyTo(output) } }
                val old = savedWelcomeImage
                Repo.setWelcomeImagePath(target.absolutePath)
                if (old.isNotBlank() && old != target.absolutePath) runCatching { File(old).delete() }'''
new = '''                val mime = context.contentResolver.getType(uri) ?: "image/jpeg"
                val ext = when (mime) { "image/png" -> "png"; "image/webp" -> "webp"; "image/gif" -> "gif"; else -> "jpg" }
                val values = ContentValues().apply {
                    put(MediaStore.Images.Media.DISPLAY_NAME, "assifa_welcome_\${System.currentTimeMillis()}.$ext")
                    put(MediaStore.Images.Media.MIME_TYPE, mime)
                    put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/Assifa")
                    put(MediaStore.Images.Media.IS_PENDING, 1)
                }
                val target = context.contentResolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
                    ?: error("Tidak dapat membuat berkas gambar")
                context.contentResolver.openInputStream(uri)?.use { input ->
                    context.contentResolver.openOutputStream(target)?.use { output -> input.copyTo(output) }
                        ?: error("Tidak dapat menulis gambar")
                } ?: error("Gambar sumber tidak dapat dibaca")
                context.contentResolver.update(target, ContentValues().apply {
                    put(MediaStore.Images.Media.IS_PENDING, 0)
                }, null, null)
                val old = savedWelcomeImage
                Repo.setWelcomeImagePath(target.toString())
                if (old.startsWith("content://")) runCatching { context.contentResolver.delete(Uri.parse(old), null, null) }'''
if old in s: s = s.replace(old, new, 1)
elif "MediaStore.Images.Media.RELATIVE_PATH" not in s: raise SystemExit("Image picker copy block missing")
s = s.replace('''            if (savedWelcomeImage.isNotBlank() && File(savedWelcomeImage).exists()) {
                T("Gambar sambutan: \${File(savedWelcomeImage).name}", 16, P.text)''',
'''            if (savedWelcomeImage.isNotBlank()) {
                T("Gambar sambutan tersimpan", 16, P.text)''')
s = s.replace('''                        runCatching { File(savedWelcomeImage).delete() }
                        Repo.setWelcomeImagePath("")''',
'''                        if (savedWelcomeImage.startsWith("content://")) runCatching {
                            context.contentResolver.delete(Uri.parse(savedWelcomeImage), null, null)
                        }
                        Repo.setWelcomeImagePath("")''')
old_banner = '''fun AccessBanner(listenerOk: Boolean, onOpenAccess: () -> Unit) {
    if (listenerOk) return
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(20.dp)).background(P.accentSoft).padding(18.dp)) {
        T("Assifa belum diizinkan membaca notifikasi WhatsApp Business.", 18)
        Spacer(Modifier.height(10.dp))
        Button(onClick = onOpenAccess, colors = ButtonDefaults.buttonColors(containerColor = P.accent)) {
            T("Aktifkan akses notifikasi", 18, Color.White)
        }
    }
}'''
new_banner = '''fun AccessBanner(listenerOk: Boolean, onOpenAccess: () -> Unit) {
    val context = LocalContext.current
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(20.dp)).background(P.accentSoft).padding(18.dp)) {
        if (!listenerOk) {
            T("Assifa memerlukan izin membaca notifikasi WhatsApp Business.", 18)
            Spacer(Modifier.height(8.dp))
            Button(onClick = onOpenAccess, colors = ButtonDefaults.buttonColors(containerColor = P.accent)) {
                T("Aktifkan akses notifikasi", 18, Color.White)
            }
        }
        T("Agar pesan masuk saat chat WhatsApp sedang terbuka dapat dibaca, aktifkan layanan aksesibilitas Assifa.", 16)
        Spacer(Modifier.height(8.dp))
        Button(onClick = {
            context.startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        }, colors = ButtonDefaults.buttonColors(containerColor = P.accent)) {
            T("Aktifkan pembaca pesan", 18, Color.White)
        }
    }
}'''
if old_banner in s: s = s.replace(old_banner, new_banner, 1)
elif "Aktifkan pembaca pesan" not in s: raise SystemExit("AccessBanner missing")
p.write_text(s, encoding="utf-8")

chat = root / "app/src/main/java/id/assifa/app/ChatAccessibilityService.kt"
chat.write_text(r'''package id.assifa.app

import android.accessibilityservice.AccessibilityService
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo
import android.graphics.Rect
import android.util.Log

class ChatAccessibilityService : AccessibilityService() {
    companion object { private const val TAG = "AssifaChatAccess" }
    private val main = Handler(Looper.getMainLooper())
    private var activeChat = ""
    private var lastVisibleMessage = ""
    private var pending = false
    private var lastHandledAt = 0L

    override fun onServiceConnected() {
        super.onServiceConnected()
        activeChat = ""
        lastVisibleMessage = ""
        Log.i(TAG, "Layanan pembaca pesan aktif")
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        if (event == null || event.packageName?.toString() != AssifaListenerService.PKG) return
        when (event.eventType) {
            AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED -> {
                val root = rootInActiveWindow
                activeChat = readChatTitle(root).orEmpty()
                lastVisibleMessage = readLatestMessage(root)?.first.orEmpty()
                Log.d(TAG, "Chat aktif=$activeChat")
            }
            AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED,
            AccessibilityEvent.TYPE_VIEW_SCROLLED,
            AccessibilityEvent.TYPE_VIEW_TEXT_CHANGED,
            AccessibilityEvent.TYPE_VIEW_TEXT_SELECTION_CHANGED -> scheduleScan()
        }
    }

    private fun scheduleScan() {
        if (pending) return
        pending = true
        main.postDelayed({
            pending = false
            runCatching { scanForNewMessage() }.onFailure { Log.w(TAG, "Pemindaian pesan gagal", it) }
        }, 350L)
    }

    private fun scanForNewMessage() {
        val root = rootInActiveWindow ?: return
        if (!hasComposer(root)) return
        val title = readChatTitle(root).orEmpty().ifBlank { "WhatsApp chat aktif" }
        if (title != activeChat) {
            activeChat = title
            lastVisibleMessage = readLatestMessage(root)?.first.orEmpty()
            Log.d(TAG, "Percakapan dikenali: $title")
            return
        }
        val latest = readLatestMessage(root) ?: return
        val text = latest.first.trim()
        if (text.isBlank() || text == lastVisibleMessage) return
        lastVisibleMessage = text
        val now = System.currentTimeMillis()
        if (now - lastHandledAt < 2500L || latest.second) return
        val seen = SeenStore.lastSeen(this, title)
        val isNew = seen == 0L || now - seen > AssifaListenerService.WELCOME_GAP_MS
        SeenStore.touch(this, title, now)
        val result = Engine.decide(text, isNew) ?: return
        lastHandledAt = now
        Log.i(TAG, "Pesan masuk terdeteksi; sumber balasan=\${result.source}")
        main.postDelayed({ sendIntoOpenChat(result.text, result.source == "Pesan sambutan") },
            result.delayMs.coerceAtLeast(350L))
    }

    private fun hasComposer(root: AccessibilityNodeInfo): Boolean {
        val nodes = ArrayList<AccessibilityNodeInfo>()
        collect(root, nodes)
        return nodes.any { it.isVisibleToUser && it.isEditable }
    }

    private fun readChatTitle(root: AccessibilityNodeInfo?): String? {
        if (root == null) return null
        val nodes = ArrayList<AccessibilityNodeInfo>()
        collect(root, nodes)
        val title = nodes.firstOrNull {
            val id = it.viewIdResourceName.orEmpty().lowercase()
            it.isVisibleToUser && (id.contains("conversation_contact_name") ||
                id.contains("conversation_title") || id.contains("toolbar_title") || id.contains("chat_title"))
        }?.text?.toString()?.trim()?.takeIf { it.isNotBlank() }
        return title ?: nodes.firstOrNull {
            val id = it.viewIdResourceName.orEmpty().lowercase()
            it.isVisibleToUser && !it.isEditable && it.text?.isNotBlank() == true &&
                (id.contains("title") || id.contains("contact_name"))
        }?.text?.toString()?.trim()?.takeIf { it.isNotBlank() }
    }

    private fun readLatestMessage(root: AccessibilityNodeInfo?): Pair<String, Boolean>? {
        if (root == null) return null
        val nodes = ArrayList<AccessibilityNodeInfo>()
        collect(root, nodes)
        val identified = nodes.filter { node ->
            val id = node.viewIdResourceName.orEmpty().lowercase()
            node.isVisibleToUser && !node.isEditable && node.text?.isNotBlank() == true &&
                (id.contains("message") || id.contains("conversation_text") || id.contains("msg_text")) &&
                !id.contains("input") && !id.contains("compose")
        }
        val candidates = if (identified.isNotEmpty()) identified else nodes.filter { node ->
            val id = node.viewIdResourceName.orEmpty().lowercase()
            val value = node.text?.toString()?.trim().orEmpty()
            node.isVisibleToUser && !node.isEditable && value.isNotBlank() && value.length <= 2000 &&
                !listOf("toolbar", "compose", "input", "timestamp", "date", "status", "button").any { id.contains(it) }
        }
        val node = candidates.maxByOrNull {
            val bounds = Rect()
            it.getBoundsInScreen(bounds)
            bounds.bottom
        } ?: return null
        val text = node.text?.toString()?.trim().orEmpty()
        var parent: AccessibilityNodeInfo? = node
        var own = false
        repeat(7) {
            val desc = parent?.contentDescription?.toString()?.lowercase().orEmpty()
            val id = parent?.viewIdResourceName?.toString()?.lowercase().orEmpty()
            if (listOf("you", "anda", "sent by you", "dikirim oleh anda", "outgoing", "message_out")
                    .any { desc.contains(it) || id.contains(it) }) own = true
            parent = parent?.parent
        }
        return text to own
    }

    private fun collect(node: AccessibilityNodeInfo, out: MutableList<AccessibilityNodeInfo>) {
        out.add(node)
        for (i in 0 until node.childCount) node.getChild(i)?.let { collect(it, out) }
    }

    private fun findAndClick(root: AccessibilityNodeInfo, hints: List<String>): Boolean {
        val nodes = ArrayList<AccessibilityNodeInfo>()
        collect(root, nodes)
        val node = nodes.firstOrNull {
            if (!it.isVisibleToUser || !it.isClickable) return@firstOrNull false
            val desc = it.contentDescription?.toString()?.lowercase().orEmpty()
            val text = it.text?.toString()?.lowercase().orEmpty()
            val id = it.viewIdResourceName.orEmpty().lowercase()
            hints.any { h -> desc.contains(h) || text.contains(h) || id.contains(h) }
        } ?: return false
        return node.performAction(AccessibilityNodeInfo.ACTION_CLICK)
    }

    private fun sendIntoOpenChat(message: String, includeImage: Boolean) {
        val root = rootInActiveWindow ?: return
        val nodes = ArrayList<AccessibilityNodeInfo>()
        collect(root, nodes)
        val input = nodes.firstOrNull { it.isVisibleToUser && it.isEditable } ?: return
        val args = Bundle().apply {
            putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, message)
        }
        if (!input.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)) {
            Log.w(TAG, "Kolom pesan tidak dapat diisi")
            return
        }
        main.postDelayed({
            val fresh = rootInActiveWindow ?: return@postDelayed
            if (findAndClick(fresh, listOf("send", "kirim"))) {
                Log.i(TAG, "Balasan teks dikirim")
                if (includeImage && Repo.state.welcomeImagePath.startsWith("content://")) {
                    main.postDelayed({ attachWelcomeImage() }, 900L)
                }
            } else Log.w(TAG, "Tombol kirim teks tidak ditemukan")
        }, 350L)
    }

    private fun attachWelcomeImage() {
        var root = rootInActiveWindow ?: return
        if (!findAndClick(root, listOf("attach", "lampirkan", "attachment"))) {
            Log.w(TAG, "Tombol lampiran WhatsApp tidak ditemukan")
            return
        }
        main.postDelayed({
            root = rootInActiveWindow ?: return@postDelayed
            if (!findAndClick(root, listOf("gallery", "galeri"))) {
                Log.w(TAG, "Menu Galeri WhatsApp tidak ditemukan")
                return@postDelayed
            }
            main.postDelayed({
                root = rootInActiveWindow ?: return@postDelayed
                val nodes = ArrayList<AccessibilityNodeInfo>()
                collect(root, nodes)
                val media = nodes.filter {
                    if (!it.isVisibleToUser || !it.isClickable) return@filter false
                    val id = it.viewIdResourceName.orEmpty().lowercase()
                    val cls = it.className?.toString().orEmpty().lowercase()
                    val desc = it.contentDescription?.toString()?.lowercase().orEmpty()
                    id.contains("thumbnail") || id.contains("media_item") ||
                        cls.contains("imageview") || desc.contains("assifa_welcome")
                }.sortedWith(compareBy<AccessibilityNodeInfo> {
                    val r = Rect(); it.getBoundsInScreen(r); r.top
                }.thenBy {
                    val r = Rect(); it.getBoundsInScreen(r); r.left
                })
                if (media.firstOrNull()?.performAction(AccessibilityNodeInfo.ACTION_CLICK) != true) {
                    Log.w(TAG, "Gambar sambutan tidak ditemukan di galeri WhatsApp")
                    return@postDelayed
                }
                main.postDelayed({
                    val preview = rootInActiveWindow ?: return@postDelayed
                    if (findAndClick(preview, listOf("send", "kirim")))
                        Log.i(TAG, "Lampiran gambar sambutan dikirim")
                    else Log.w(TAG, "Tombol kirim gambar tidak ditemukan")
                }, 800L)
            }, 1000L)
        }, 600L)
    }

    override fun onInterrupt() { }
}
''', encoding="utf-8")
print("Runtime repair applied.")
