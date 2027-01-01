#!/usr/bin/env python3
from pathlib import Path
import re
import shutil
import sys
import base64
import zlib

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
sw_text = re.sub(r"const CACHE = .*?;", "const CACHE = 'sidequest-2027-v13';", sw_text, count=1)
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

# Add the Gemini-style master roadmap and goal move interactions without replacing SIDEQUEST data logic.
planner_patch = zlib.decompress(base64.b64decode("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")).decode("utf-8")
patch_namespace = {}
exec(compile(planner_patch, str(repo_root / "scripts" / "patch_app.py"), "exec"), patch_namespace)
patch_namespace["patch_app"](app)

# Month-aware weekly board: include this month's active goals plus full-year routines.
monthly_namespace = {}
monthly_script = (repo_root / "scripts" / "patch_monthly_week.py").read_text(encoding="utf-8")
exec(compile(monthly_script, str(repo_root / "scripts" / "patch_monthly_week.py"), "exec"), monthly_namespace)
monthly_namespace["patch_app"](app)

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
if "sidequest-2027-v13" not in sw.read_text(encoding="utf-8"):
    raise SystemExit("Service worker cache version was not bumped")
if "Gemini-inspired SIDEQUEST UI" not in (site / "gemini-ui.css").read_text(encoding="utf-8"):
    raise SystemExit("Gemini UI stylesheet was not copied")
planner_js = app.read_text(encoding="utf-8")
for marker in ["2027 Master Roadmap", "data-plan-drop-month", "data-plan-drop-day", "goalScheduleForm", "isGoalScheduledInMonth", "YEAR-LONG", "focus goals", "Every other week", "roadmap-year-pool-visible"]:
    if marker not in planner_js:
        raise SystemExit(f"Planner interaction missing: {marker}")
print("Gemini UI, cloud sync and PWA assets patched and verified.")
