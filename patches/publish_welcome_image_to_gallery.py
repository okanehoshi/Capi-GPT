from pathlib import Path

p = Path("app/src/main/java/id/assifa/app/ChatAccessibilityService.kt")
s = p.read_text(encoding="utf-8")

imports = [
    "import android.content.ContentValues",
    "import android.os.Build",
    "import android.os.Environment",
    "import android.provider.MediaStore",
    "import java.io.File",
]
anchor = "import android.content"
for imp in imports:
    if imp not in s:
        # insert imports after package declaration
        pos = s.find("\n", s.find("package "))
        s = s[:pos + 1] + imp + "\n" + s[pos + 1:]

old = '''    private fun attachWelcomeImage() {
        var root = rootInActiveWindow ?: return
'''
new = '''    private fun attachWelcomeImage() {
        if (!publishWelcomeImageToGallery()) {
            Log.w(TAG, "Gambar sambutan gagal disiapkan di Galeri")
            return
        }
        var root = rootInActiveWindow ?: return
'''
if old not in s:
    raise SystemExit("attachWelcomeImage anchor not found")
s = s.replace(old, new, 1)

marker = "    override fun onInterrupt() { }"
fn = '''    // WhatsApp's notification reply action only exposes text input. For the
    // no-cost foreground path, publish the app-private image to MediaStore so
    // WhatsApp's own Gallery picker can actually see the selected image.
    private fun publishWelcomeImageToGallery(): Boolean {
        return try {
            val source = File(Repo.state.welcomeImagePath)
            if (!source.isFile || !source.canRead()) return false

            val ext = source.extension.lowercase().ifBlank { "jpg" }
            val mime = when (ext) {
                "png" -> "image/png"
                "webp" -> "image/webp"
                "gif" -> "image/gif"
                else -> "image/jpeg"
            }
            val displayName = "Assifa_Welcome_Image.$ext"
            val resolver = contentResolver
            val collection = MediaStore.Images.Media.EXTERNAL_CONTENT_URI

            // Replace our previous published copy to avoid filling the gallery
            // with duplicates every time an automatic reply is sent.
            resolver.query(
                collection,
                arrayOf(MediaStore.Images.Media._ID),
                "${MediaStore.Images.Media.DISPLAY_NAME}=?",
                arrayOf(displayName),
                null
            )?.use { cursor ->
                val idColumn = cursor.getColumnIndexOrThrow(MediaStore.Images.Media._ID)
                while (cursor.moveToNext()) {
                    val oldUri = Uri.withAppendedPath(collection, cursor.getLong(idColumn).toString())
                    runCatching { resolver.delete(oldUri, null, null) }
                }
            }

            val values = ContentValues().apply {
                put(MediaStore.Images.Media.DISPLAY_NAME, displayName)
                put(MediaStore.Images.Media.MIME_TYPE, mime)
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    put(MediaStore.Images.Media.RELATIVE_PATH, Environment.DIRECTORY_PICTURES + "/Assifa")
                    put(MediaStore.Images.Media.IS_PENDING, 1)
                }
            }
            val uri = resolver.insert(collection, values) ?: return false
            try {
                resolver.openOutputStream(uri)?.use { output ->
                    source.inputStream().use { input -> input.copyTo(output) }
                } ?: throw IllegalStateException("MediaStore output stream unavailable")
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    val ready = ContentValues().apply { put(MediaStore.Images.Media.IS_PENDING, 0) }
                    resolver.update(uri, ready, null, null)
                }
                Log.i(TAG, "Gambar sambutan tersedia di Galeri WhatsApp: $displayName")
                true
            } catch (e: Exception) {
                runCatching { resolver.delete(uri, null, null) }
                throw e
            }
        } catch (e: Exception) {
            Log.w(TAG, "Gagal menyalin gambar ke MediaStore", e)
            false
        }
    }

'''
if marker not in s:
    raise SystemExit("onInterrupt anchor not found")
if "publishWelcomeImageToGallery()" not in s:
    raise SystemExit("image publish insertion failed")
if "private fun publishWelcomeImageToGallery()" not in s:
    s = s.replace(marker, fn + marker, 1)

p.write_text(s, encoding="utf-8")
print("Private image is now published to MediaStore before WhatsApp Gallery automation.")
