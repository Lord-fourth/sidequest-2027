#!/usr/bin/env python3
from pathlib import Path
import re
import sys

site = Path(sys.argv[1] if len(sys.argv) > 1 else "_site")
repo_root = Path(__file__).resolve().parent.parent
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

# Append the design-only refinement layer to the existing app stylesheet.
# The bundled data model and application JavaScript are intentionally untouched.
ux_source = repo_root / "ux-polish.css"
styles = site / "styles.css"
if not ux_source.exists() or not styles.exists():
    raise SystemExit("UX stylesheet or base styles.css is missing")
base_css = styles.read_text(encoding="utf-8")
ux_css = ux_source.read_text(encoding="utf-8")
marker = "/* SIDEQUEST UX polish v1"
if marker not in base_css:
    styles.write_text(base_css.rstrip() + "\n\n" + ux_css + "\n", encoding="utf-8")

# Keep the old client cache from pinning an earlier build.
sw = site / "sw.js"
if sw.exists():
    text = sw.read_text(encoding="utf-8")
    text = re.sub(r"const CACHE = ['\\"][^'\\"]+['\\"];", "const CACHE = 'sidequest-2027-v3';", text, count=1)
    m = re.search(r"const FILES = \\[(.*?)\\];", text, flags=re.S)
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
if "SIDEQUEST UX polish v1" not in styles.read_text(encoding="utf-8"):
    raise SystemExit("UX stylesheet was not appended")
print("Cloud sync and UX polish assets patched and verified.")
