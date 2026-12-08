from pathlib import Path

root = Path('.')
manifest = root / 'app/src/main/AndroidManifest.xml'
text = manifest.read_text()
if 'ChatAccessibilityService' not in text:
    text = text.replace('    </application>', '''        <service
            android:name=".ChatAccessibilityService"
            android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE"
            android:exported="true"
            android:label="Assifa - Balasan saat chat terbuka">
            <intent-filter>
                <action android:name="android.accessibilityservice.AccessibilityService" />
            </intent-filter>
            <meta-data
                android:name="android.accessibilityservice"
                android:resource="@xml/assifa_accessibility_service" />
        </service>
    </application>''')
    manifest.write_text(text)

xml = root / 'app/src/main/res/xml/assifa_accessibility_service.xml'
xml.parent.mkdir(parents=True, exist_ok=True)
xml.write_text('''<?xml version="1.0" encoding="utf-8"?>
<accessibility-service xmlns:android="http://schemas.android.com/apk/res/android"
    android:accessibilityEventTypes="typeWindowStateChanged|typeWindowContentChanged|typeViewScrolled"
    android:accessibilityFeedbackType="feedbackGeneric"
    android:notificationTimeout="250"
    android:canRetrieveWindowContent="true"
    android:canPerformGestures="false"
    android:description="@string/accessibility_service_description"
    android:packageNames="com.whatsapp.w4b" />
''')

strings = root / 'app/src/main/res/values/strings.xml'
s = strings.read_text()
if 'accessibility_service_description' not in s:
    s = s.replace('</resources>', '    <string name="accessibility_service_description">Mendeteksi pesan baru pada percakapan WhatsApp Business yang sedang dibuka untuk menjalankan aturan balasan Assifa.</string>\n</resources>')
    strings.write_text(s)

service = root / 'app/src/main/java/id/assifa/app/ChatAccessibilityService.kt'
service.write_text(r'''package id.assifa.app

import android.accessibilityservice.AccessibilityService
import android.os.Handler
import android.os.Looper
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo
import android.os.Bundle
import android.util.Log

/** Membaca pesan baru saat WhatsApp Business sedang berada di layar. */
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
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        if (event == null || event.packageName?.toString() != AssifaListenerService.PKG) return
        when (event.eventType) {
            AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED -> {
                activeChat = readChatTitle(rootInActiveWindow).orEmpty()
                lastVisibleMessage = readLatestMessage(rootInActiveWindow)?.first.orEmpty()
            }
            AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED,
            AccessibilityEvent.TYPE_VIEW_SCROLLED -> scheduleScan()
        }
    }

    private fun scheduleScan() {
        if (pending) return
        pending = true
        main.postDelayed({
            pending = false
            try { scanForNewMessage() } catch (e: Exception) { Log.w(TAG, "Scan gagal", e) }
        }, 450L)
    }

    private fun scanForNewMessage() {
        val root = rootInActiveWindow ?: return
        val title = readChatTitle(root).orEmpty()
        if (title.isBlank() || title == "WhatsApp Business" || title == "WhatsApp") return
        if (title != activeChat) {
            activeChat = title
            lastVisibleMessage = readLatestMessage(root)?.first.orEmpty()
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
        main.postDelayed({ sendIntoOpenChat(result.text) }, result.delayMs.coerceAtLeast(350L))
    }

    private fun readChatTitle(root: AccessibilityNodeInfo?): String? {
        if (root == null) return null
        val nodes = ArrayList<AccessibilityNodeInfo>()
        collect(root, nodes)
        return nodes.firstOrNull {
            val id = it.viewIdResourceName.orEmpty()
            id.contains("conversation_contact_name") || id.contains("conversation_title") || id.contains("toolbar_title")
        }?.text?.toString()?.trim()?.takeIf { it.isNotBlank() }
    }

    private fun readLatestMessage(root: AccessibilityNodeInfo?): Pair<String, Boolean>? {
        if (root == null) return null
        val nodes = ArrayList<AccessibilityNodeInfo>()
        collect(root, nodes)
        val messageNodes = nodes.filter {
            val id = it.viewIdResourceName.orEmpty().lowercase()
            it.isVisibleToUser && it.text?.isNotBlank() == true &&
                (id.contains("message_text") || id.contains("text_message") || id.contains("quoted_message"))
        }
        val node = messageNodes.lastOrNull() ?: return null
        val text = node.text?.toString()?.trim().orEmpty()
        var p: AccessibilityNodeInfo? = node
        var own = false
        repeat(4) {
            val desc = p?.contentDescription?.toString()?.lowercase().orEmpty()
            if (desc.contains("you") || desc.contains("anda") || desc.contains("sent by you") || desc.contains("dikirim oleh anda")) own = true
            p = p?.parent
        }
        return text to own
    }

    private fun collect(node: AccessibilityNodeInfo, out: MutableList<AccessibilityNodeInfo>) {
        out.add(node)
        for (i in 0 until node.childCount) node.getChild(i)?.let { collect(it, out) }
    }

    private fun sendIntoOpenChat(message: String) {
        val root = rootInActiveWindow ?: return
        val nodes = ArrayList<AccessibilityNodeInfo>()
        collect(root, nodes)
        val input = nodes.firstOrNull {
            it.isVisibleToUser && it.isEditable && it.className?.toString()?.contains("EditText") == true
        } ?: return
        val args = Bundle().apply { putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, message) }
        if (!input.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)) return
        main.postDelayed({
            val fresh = rootInActiveWindow ?: return@postDelayed
            val all = ArrayList<AccessibilityNodeInfo>()
            collect(fresh, all)
            val send = all.firstOrNull {
                val id = it.viewIdResourceName.orEmpty().lowercase()
                val desc = it.contentDescription?.toString()?.lowercase().orEmpty()
                it.isVisibleToUser && (id.endsWith("send") || id.contains("send_button") || desc == "send" || desc == "kirim")
            }
            send?.performAction(AccessibilityNodeInfo.ACTION_CLICK)
        }, 250L)
    }

    override fun onInterrupt() { }
}
''')

main = root / 'app/src/main/java/id/assifa/app/MainActivity.kt'
m = main.read_text()
m = m.replace('onOpenAccess = { startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)) },', 'onOpenAccess = { startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)) },\n                onOpenChatAccessibility = { startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) },')
m = m.replace('    onOpenAccess: () -> Unit,\n    onBattery: () -> Unit,', '    onOpenAccess: () -> Unit,\n    onOpenChatAccessibility: () -> Unit,\n    onBattery: () -> Unit,')
m = m.replace('MainContent(listenerOk, onOpenAccess, onBattery, onExport, onImport, onAddTone)', 'MainContent(listenerOk, onOpenAccess, onOpenChatAccessibility, onBattery, onExport, onImport, onAddTone)')
m = m.replace('fun MainContent(\n    listenerOk: Boolean,\n    onOpenAccess: () -> Unit,\n    onBattery: () -> Unit,', 'fun MainContent(\n    listenerOk: Boolean,\n    onOpenAccess: () -> Unit,\n    onOpenChatAccessibility: () -> Unit,\n    onBattery: () -> Unit,')
m = m.replace('PengaturanScreen(listenerOk, diluarOpen, { diluarOpen = it }, onOpenAccess, onBattery, onExport, onImport, onAddTone)', 'PengaturanScreen(listenerOk, diluarOpen, { diluarOpen = it }, onOpenAccess, onOpenChatAccessibility, onBattery, onExport, onImport, onAddTone)')
main.write_text(m)

screens = root / 'app/src/main/java/id/assifa/app/ScreensB.kt'
s = screens.read_text()
s = s.replace('    onOpenAccess: () -> Unit,\n    onBattery: () -> Unit,', '    onOpenAccess: () -> Unit,\n    onOpenChatAccessibility: () -> Unit,\n    onBattery: () -> Unit,')
needle = '        item { AccessBanner(listenerOk, onOpenAccess) }\n'
insert = needle + '''\n        item {
            Section("Balasan saat chat terbuka") {
                T("Agar aturan tetap berjalan ketika percakapan WhatsApp Business sedang dibuka, aktifkan aksesibilitas Assifa.", 16, P.dim)
                Spacer(Modifier.height(10.dp))
                Button(onClick = onOpenChatAccessibility, colors = ButtonDefaults.buttonColors(containerColor = P.accent)) {
                    T("Aktifkan aksesibilitas chat", 18, Color.White)
                }
            }
        }
'''
if 'Balasan saat chat terbuka' not in s:
    s = s.replace(needle, insert, 1)
screens.write_text(s)
