from pathlib import Path

base = Path("app/src/main/java/id/assifa/app")

# Notification reply: attach the welcome image only for the actual welcome rule.
p = base / "AssifaListenerService.kt"
s = p.read_text(encoding="utf-8")
old = "if (sendReply(action, result.text)) {"
new = "if (sendReply(action, result.text, includeImage = result.source == \"Pesan sambutan\")) {"
if s.count(old) != 1:
    raise SystemExit(f"ABORT: expected one notification send call, found {s.count(old)}")
s = s.replace(old, new, 1)

old = "private fun sendReply(action: Notification.Action, reply: String): Boolean {"
new = "private fun sendReply(action: Notification.Action, reply: String, includeImage: Boolean): Boolean {"
if s.count(old) != 1:
    raise SystemExit(f"ABORT: expected one sendReply declaration, found {s.count(old)}")
s = s.replace(old, new, 1)

old = "        val imagePath = Repo.state.welcomeImagePath\n        if (imagePath.isNotBlank()) {"
new = "        val imagePath = if (includeImage) Repo.state.welcomeImagePath else \"\"\n        if (imagePath.isNotBlank()) {"
if s.count(old) != 1:
    raise SystemExit(f"ABORT: expected one notification image gate, found {s.count(old)}")
s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")
print("PASS: notification path only attaches image to welcome response")

# Foreground/open-chat path: do not copy private image to MediaStore/Gallery.
p = base / "ChatAccessibilityService.kt"
s = p.read_text(encoding="utf-8")
old = "main.postDelayed({ sendIntoOpenChat(result.text, true) },"
new = "main.postDelayed({ sendIntoOpenChat(result.text, result.source == \"Pesan sambutan\") },"
if s.count(old) != 1:
    raise SystemExit(f"ABORT: expected one open-chat send call, found {s.count(old)}")
s = s.replace(old, new, 1)

gallery_call = """                if (includeImage && Repo.state.welcomeImagePath.isNotBlank()) {
                    main.postDelayed({ attachWelcomeImage() }, 900L)
                }
"""
if s.count(gallery_call) != 1:
    raise SystemExit("ABORT: expected one Gallery automation call")
s = s.replace(gallery_call, "", 1)

start = s.find("    private fun attachWelcomeImage() {")
end = s.find("    override fun onInterrupt() { }", start)
if start < 0 or end < 0:
    raise SystemExit("ABORT: Gallery automation method boundaries not found")
s = s[:start] + s[end:]
p.write_text(s, encoding="utf-8")
print("PASS: removed Gallery/MediaStore automation; welcome image stays app-private")
