from pathlib import Path

root = Path(".")
manifest = root / "app/src/main/AndroidManifest.xml"
m = manifest.read_text(encoding="utf-8")

# Register the text-only accessibility service used when the WhatsApp chat is open.
service = """
        <service
            android:name=".ChatAccessibilityService"
            android:exported="true"
            android:label="Assifa pembaca pesan WhatsApp"
            android:permission="android.permission.BIND_ACCESSIBILITY_SERVICE">
            <intent-filter><action android:name="android.accessibilityservice.AccessibilityService" /></intent-filter>
            <meta-data android:name="android.accessibilityservice" android:resource="@xml/assifa_accessibility_service" />
        </service>
"""
if ".ChatAccessibilityService" not in m:
    if "</application>" not in m:
        raise SystemExit("ABORT: application closing tag missing from manifest")
    m = m.replace("    </application>", service + "    </application>", 1)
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

# Keep the access banner useful for both notification replies and open-chat text replies.
p = root / "app/src/main/java/id/assifa/app/ScreensA.kt"
s = p.read_text(encoding="utf-8")
if "import android.provider.Settings" not in s:
    if "import android.content.Intent" not in s:
        raise SystemExit("ABORT: cannot safely add Settings import")
    s = s.replace("import android.content.Intent", "import android.content.Intent\\nimport android.provider.Settings", 1)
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
if old_banner in s:
    s = s.replace(old_banner, new_banner, 1)
elif "Aktifkan pembaca pesan" not in s:
    raise SystemExit("ABORT: AccessBanner anchor mismatch")
p.write_text(s, encoding="utf-8")
print("PASS: text-only accessibility service and access banner configured")
