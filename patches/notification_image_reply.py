from pathlib import Path

root = Path('.')
service_path = root / 'app/src/main/java/id/assifa/app/AssifaListenerService.kt'
s = service_path.read_text(encoding='utf-8')

for imp in ('import android.net.Uri', 'import java.io.File', 'import androidx.core.content.FileProvider'):
    if imp not in s:
        anchor = 'import android.os.Bundle'
        s = s.replace(anchor, anchor + '\\n' + imp, 1)

old = '''    private fun sendReply(action: Notification.Action, reply: String): Boolean {
        val inputs = action.remoteInputs ?: return false
        val intent = Intent().addFlags(Intent.FLAG_RECEIVER_FOREGROUND)
        val bundle = Bundle()
        inputs.forEach { bundle.putCharSequence(it.resultKey, reply) }
        RemoteInput.addResultsToIntent(inputs, intent, bundle)
        return try {
            action.actionIntent.send(this, 0, intent)
            true
        } catch (e: PendingIntent.CanceledException) {
            Log.w("Assifa", "Balasan dibatalkan", e)
            false
        }
    }'''

new = '''    private fun sendReply(action: Notification.Action, reply: String): Boolean {
        val inputs = action.remoteInputs ?: return false
        val intent = Intent().addFlags(Intent.FLAG_RECEIVER_FOREGROUND or Intent.FLAG_GRANT_READ_URI_PERMISSION)
        val bundle = Bundle()
        inputs.filterNot { it.isDataOnly }.forEach { bundle.putCharSequence(it.resultKey, reply) }
        if (bundle.size() > 0) RemoteInput.addResultsToIntent(inputs, intent, bundle)

        // Attach the private image through Android's data RemoteInput channel when
        // the target notification action explicitly advertises image MIME support.
        val imagePath = Repo.state.welcomeImagePath
        if (imagePath.isNotBlank()) {
            val imageFile = File(imagePath)
            if (imageFile.isFile && imageFile.canRead()) {
                val mime = when (imageFile.extension.lowercase()) {
                    "png" -> "image/png"
                    "webp" -> "image/webp"
                    "gif" -> "image/gif"
                    else -> "image/jpeg"
                }
                val dataInput = inputs.firstOrNull { input ->
                    input.allowedDataTypes?.any { it == mime || it == "image/*" || it == "*/*" } == true
                }
                if (dataInput != null) {
                    try {
                        val uri = FileProvider.getUriForFile(this, "$packageName.fileprovider", imageFile)
                        RemoteInput.addDataResultToIntent(dataInput, intent, mapOf(mime to uri))
                        Log.i("Assifa", "Image attachment added to notification reply ($mime)")
                    } catch (e: Exception) {
                        Log.w("Assifa", "Could not prepare image attachment", e)
                    }
                } else {
                    Log.i("Assifa", "WhatsApp notification reply action does not advertise image attachment support")
                }
            } else {
                Log.w("Assifa", "Private image file is missing or unreadable: $imagePath")
            }
        }

        return try {
            action.actionIntent.send(this, 0, intent)
            true
        } catch (e: PendingIntent.CanceledException) {
            Log.w("Assifa", "Balasan dibatalkan", e)
            false
        }
    }'''

if old in s:
    s = s.replace(old, new, 1)
elif 'Image attachment added to notification reply' not in s:
    raise SystemExit('sendReply anchor not found; refusing incomplete patch')
service_path.write_text(s, encoding='utf-8')

manifest_path = root / 'app/src/main/AndroidManifest.xml'
m = manifest_path.read_text(encoding='utf-8')
provider = '''
        <provider
            android:name="androidx.core.content.FileProvider"
            android:authorities="${applicationId}.fileprovider"
            android:exported="false"
            android:grantUriPermissions="true">
            <meta-data
                android:name="android.support.FILE_PROVIDER_PATHS"
                android:resource="@xml/assifa_file_paths" />
        </provider>
'''
if 'androidx.core.content.FileProvider' not in m:
    if '</application>' not in m:
        raise SystemExit('Manifest application closing tag missing')
    m = m.replace('    </application>', provider + '    </application>', 1)
manifest_path.write_text(m, encoding='utf-8')

xml_dir = root / 'app/src/main/res/xml'
xml_dir.mkdir(parents=True, exist_ok=True)
(xml_dir / 'assifa_file_paths.xml').write_text('''<?xml version="1.0" encoding="utf-8"?>
<paths xmlns:android="http://schemas.android.com/apk/res/android">
    <files-path name="private_image_library" path="image-library/" />
    <files-path name="welcome_media" path="welcome-media/" />
</paths>
''', encoding='utf-8')
print('Notification image attachment bridge applied.')
