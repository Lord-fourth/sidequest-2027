#!/usr/bin/env python3
from pathlib import Path
import re
import shutil
import sys

site = Path(sys.argv[1] if len(sys.argv) > 1 else "_site")
repo_root = Path(__file__).resolve().parent.parent
index = site / "index.html"
html = index.read_text(encoding="utf-8")

# Copy the new Gemini-inspired visual layer into the Pages artifact.
theme_source = repo_root / "gemini-ui.css"
if not theme_source.exists():
    raise SystemExit("Gemini UI stylesheet is missing from the repository")
shutil.copyfile(theme_source, site / "gemini-ui.css")

font_links = '''  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700;800&display=swap" rel="stylesheet">
'''
if "fonts.googleapis.com/css2?family=Inter" not in html:
    html = html.replace('  <link rel="stylesheet" href="styles.css">',
                        '  <link rel="stylesheet" href="styles.css">\n' + font_links.rstrip())

cloud_css = '<link rel="stylesheet" href="cloud-sync.css">'
if cloud_css not in html:
    html = html.replace("</head>", "  " + cloud_css + "\n</head>", 1)

gemini_css = '<link rel="stylesheet" href="gemini-ui.css">'
if gemini_css not in html:
    html = html.replace("</head>", "  " + gemini_css + "\n</head>", 1)

html = re.sub(r'<meta name="theme-color" content="[^"]*">',
              '<meta name="theme-color" content="#0B0E14">', html, count=1)
index.write_text(html, encoding="utf-8")

# Keep Supabase client/config/cloud sync after the existing SIDEQUEST app.
script_tag = '<script src="./cloud-sync.js"></script>'
if script_tag not in html:
    injection = '''
  <script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2"></script>
  <script src="./cloud-config.js"></script>
  <script src="./cloud-sync.js"></script>
'''
    if "</body>" not in html:
        raise SystemExit("index.html is missing </body>")
    html = html.replace("</body>", injection + "</body>", 1)
    index.write_text(html, encoding="utf-8")

# Match installed PWA chrome to the new dark theme.
manifest = site / "manifest.webmanifest"
manifest_text = manifest.read_text(encoding="utf-8")
manifest_text = re.sub(r'"background_color"\s*:\s*"[^"]+"',
                       '"background_color": "#0B0E14"', manifest_text)
manifest_text = re.sub(r'"theme_color"\s*:\s*"[^"]+"',
                       '"theme_color": "#0B0E14"', manifest_text)
manifest.write_text(manifest_text, encoding="utf-8")

# Precache new styles/assets and force older installed PWAs to refresh.
sw = site / "sw.js"
sw_text = sw.read_text(encoding="utf-8")
sw_text = re.sub(r"const CACHE = .*?;", "const CACHE = 'sidequest-2027-v4';", sw_text, count=1)
files_match = re.search(r"const FILES = \[(.*?)\];", sw_text, flags=re.S)
if files_match:
    files = files_match.group(1)
    for item in ["'./gemini-ui.css'", "'./cloud-config.js'", "'./cloud-sync.js'", "'./cloud-sync.css'"]:
        if item not in files:
            files = files.rstrip() + ", " + item
    sw_text = sw_text[:files_match.start(1)] + files + sw_text[files_match.end(1):]
sw.write_text(sw_text, encoding="utf-8")

# Keep cloud/local privacy wording and adapt one light inline tile to dark surfaces.
app = site / "app.js"
app_text = app.read_text(encoding="utf-8")
app_text = app_text.replace("'#efede5'", "'var(--surface-2)'")
app_text = app_text.replace(
    "Your records are stored locally in this browser.",
    "Your records are stored locally and sync to your private cloud account when you sign in."
)
app_text = app_text.replace(
    "Your data stays private in this browser. Export a backup from Settings to protect your records.",
    "Your records remain available offline. Sign in to sync privately across devices, and export a backup regularly."
)
app.write_text(app_text, encoding="utf-8")

for name in ["index.html", "styles.css", "app.js", "data.js", "gemini-ui.css",
             "cloud-config.js", "cloud-sync.js", "cloud-sync.css",
             "manifest.webmanifest", "sw.js"]:
    path = site / name
    if not path.exists() or path.stat().st_size == 0:
        raise SystemExit(f"Required file missing or empty: {name}")
patched = index.read_text(encoding="utf-8")
for token in [gemini_css, cloud_css, script_tag, "fonts.googleapis.com/css2?family=Inter"]:
    if token not in patched:
        raise SystemExit(f"Missing required asset reference: {token}")
if "sidequest-2027-v4" not in sw.read_text(encoding="utf-8"):
    raise SystemExit("Service worker cache version was not bumped")
if "Gemini-inspired SIDEQUEST UI" not in (site / "gemini-ui.css").read_text(encoding="utf-8"):
    raise SystemExit("Gemini UI stylesheet was not copied")
print("Gemini UI, cloud sync and PWA assets patched and verified.")
