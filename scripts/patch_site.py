#!/usr/bin/env python3
from pathlib import Path
import re
import sys

site = Path(sys.argv[1] if len(sys.argv) > 1 else "_site")
index = site / "index.html"
html = index.read_text(encoding="utf-8")

css_tag = '<link rel="stylesheet" href="./cloud-sync.css">'
if css_tag not in html:
    html = html.replace("</head>", "  " + css_tag + "\n</head>", 1)

script_tag = '<script src="./cloud-sync.js"></script>'
if script_tag not in html:
    injection = """
  <script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2"></script>
  <script src="./cloud-config.js"></script>
  <script src="./cloud-sync.js"></script>
"""
    if "</body>" not in html:
        raise SystemExit("index.html is missing </body>")
    html = html.replace("</body>", injection + "</body>", 1)
index.write_text(html, encoding="utf-8")

# Keep the old client cache from pinning an earlier build.
sw = site / "sw.js"
if sw.exists():
    text = sw.read_text(encoding="utf-8")
    text = re.sub(r"const CACHE = ['\"][^'\"]+['\"];", "const CACHE = 'sidequest-2027-v2';", text, count=1)
    m = re.search(r"const FILES = \[(.*?)\];", text, flags=re.S)
    if m:
        files = m.group(1)
        for item in ["'./cloud-config.js'", "'./cloud-sync.js'", "'./cloud-sync.css'"]:
            if item not in files:
                files = files.rstrip() + ", " + item
        text = text[:m.start(1)] + files + text[m.end(1):]
    sw.write_text(text, encoding="utf-8")

# The local settings are only considered activity when meaningful progress exists.
cloud = site / "cloud-sync.js"
cloud_text = cloud.read_text(encoding="utf-8")
cloud_text = cloud_text.replace("      Object.keys(value.settings || {}).length > 0 ||\n", "")
cloud.write_text(cloud_text, encoding="utf-8")

# Reflect the cloud/local hybrid model in the settings and privacy copy where those strings exist.
app = site / "app.js"
app_text = app.read_text(encoding="utf-8")
app_text = app_text.replace(
    "Your records are stored locally in this browser.",
    "Your records are stored locally and sync to your private cloud account when you sign in."
)
app_text = app_text.replace(
    "Your data stays private in this browser. Export a backup from Settings to protect your records.",
    "Your records remain available offline. Sign in to sync privately across devices, and export a backup regularly."
)
app.write_text(app_text, encoding="utf-8")

for name in ["index.html", "styles.css", "app.js", "data.js", "cloud-config.js", "cloud-sync.js", "cloud-sync.css", "manifest.webmanifest", "sw.js"]:
    p = site / name
    if not p.exists() or p.stat().st_size == 0:
        raise SystemExit(f"Required file missing or empty: {name}")
if script_tag not in index.read_text(encoding="utf-8"):
    raise SystemExit("Cloud sync script tag was not inserted")
print("Cloud sync assets patched and verified.")
