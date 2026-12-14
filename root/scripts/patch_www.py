#!/usr/bin/env python3
"""Customize KasmVNC web UI for sid-bio-linux: single display, clean sidebar, DNA favicon, no mode toasts."""

import os
import re
import shutil
import sys
from pathlib import Path

FAVICON_TAGS = (
    '<meta charset="utf-8">'
    '<link rel="icon" type="image/png" href="./favicon.png">'
    '<link rel="apple-touch-icon" href="./favicon.png">'
)

HIDE_STYLE = (
    "<style>#noVNC_notification_overlay,#noVNC_displays_button{display:none!important;}</style></head>"
)

SIDEBAR_HEADER = (
    '<div style="padding:12px 10px 10px;text-align:center;'
    'border-bottom:1px solid rgba(255,255,255,.14);margin-bottom:8px;">'
    '<div style="font-weight:700;font-size:15px;color:#fff;margin-bottom:8px;">sid-bio-linux</div>'
    '<div style="display:flex;gap:6px;justify-content:center;flex-wrap:wrap;margin-bottom:8px;">'
    '<a href="/files/" target="_blank" style="display:inline-block;padding:6px 10px;'
    'background:#2d7ff9;color:#fff;border-radius:6px;text-decoration:none;'
    'font-size:12px;font-weight:600;">Upload / Files</a>'
    '<a href="/files/viewer" target="_blank" style="display:inline-block;padding:6px 10px;'
    'background:#232a38;color:#fff;border:1px solid #445066;border-radius:6px;text-decoration:none;'
    'font-size:12px;font-weight:600;">3D Viewer</a></div>'
    '<button id="bio-pause-btn" type="button" aria-pressed="false" '
    'style="width:100%;padding:5px 8px;background:#262b36;color:#e8eaed;'
    'border:1px solid #3c4456;border-radius:6px;font-size:12px;cursor:pointer;margin-bottom:6px;">'
    'Pause Display</button>'
    '<label style="display:flex;align-items:center;justify-content:center;gap:6px;'
    'font-size:11px;color:#b5bcc8;cursor:pointer;">'
    '<input id="bio-autopause-chk" type="checkbox" checked> Auto-pause hidden tab</label></div>'
)

UX_SCRIPT_TAG = '<script defer src="./bio-ux.js"></script></body>'


def _replace_checked(text: str, old: str, new: str, label: str, path: Path) -> str:
    if old not in text:
        print(f"[patch_www] warning: pattern {label!r} not found in {path.name}", file=sys.stderr)
        return text
    return text.replace(old, new)


def patch_www(www_dir: Path, dna_icon: Path) -> None:
    """Apply sid-bio-linux UI branding and single-display patches under www_dir."""
    if dna_icon.exists():
        shutil.copy2(dna_icon, www_dir / "favicon.png")
    else:
        print(f"[patch_www] warning: DNA icon not found at {dna_icon}", file=sys.stderr)

    for old_icon in (www_dir / "assets").glob("368_kasm_logo_only_*.png"):
        old_icon.unlink(missing_ok=True)

    html_patched = 0
    for name in ("index.html", "vnc.html"):
        path = www_dir / name
        if not path.exists():
            continue
        html_patched += 1
        text = path.read_text(encoding="utf-8")
        text = _replace_checked(text, "<title>KasmVNC</title>", "<title>sid-bio-linux</title>", "title", path)
        text = re.sub(r'<link rel="(?:apple-touch-)?icon"[^>]*368_kasm_logo_only_[^>]*>', "", text)
        text = text.replace('<meta charset="utf-8">', FAVICON_TAGS, 1)
        text = text.replace("</head>", HIDE_STYLE, 1)
        text = text.replace("KasmVNC encountered an error:", "Desktop encountered an error:")
        text = text.replace("Enable KasmVNC Keyboard Shortcuts", "Enable Keyboard Shortcuts")
        text = re.sub(r'<h1 class="noVNC_logo".*?</h1>', SIDEBAR_HEADER, text, flags=re.S)
        if "bio-ux.js" not in text:
            text = text.replace("</body>", UX_SCRIPT_TAG, 1)
        path.write_text(text, encoding="utf-8")

    if html_patched == 0:
        print(f"[patch_www] warning: no index.html or vnc.html found in {www_dir}", file=sys.stderr)

    js_files = sorted((www_dir / "assets").glob("ui-*.js"))
    if not js_files:
        print(f"[patch_www] warning: no ui-*.js bundles found in {www_dir / 'assets'}", file=sys.stderr)

    for js_path in js_files:
        js = js_path.read_text(encoding="utf-8")
        js = _replace_checked(js, 'const Sx="KasmVNC"', 'const Sx="sid-bio-linux"', "app-title", js_path)
        js = js.replace('document.title=n.detail.name+" - "+Sx', 'document.title="sid-bio-linux"')
        js = js.replace('rr("Connected (unencrypted) to ")', 'rr("Connected to ")')
        js = js.replace('identify(n){Al("1")}', 'identify(n){}')
        js = js.replace('o.showControlInput("noVNC_displays_button")', 'void 0')
        js = js.replace(
            '(!Qt()||o.getSettingElement(_t.SHOW_NOTIFICATIONS)||hr(_t.SHOW_NOTIFICATIONS))&&Al(s||"Mode Changed")',
            'void 0',
        )
        js_path.write_text(js, encoding="utf-8")


if __name__ == "__main__":
    patch_www(
        Path(os.environ.get("KASMVNC_WWW_DIR", "/usr/share/kasmvnc/www")),
        Path(os.environ.get("VMD_ICON_PATH", "/usr/share/pixmaps/vmd.png")),
    )
