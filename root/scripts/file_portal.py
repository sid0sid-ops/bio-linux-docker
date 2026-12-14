#!/usr/bin/env python3
"""Minimal local browser file upload/download portal for /workspace/files."""

import html
import json
import os
import tempfile
import urllib.parse
from email.parser import BytesParser
from email.policy import default
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

FILES_DIR = Path(os.environ.get("FILES_DIR", "/workspace/files")).resolve()
PORT = int(os.environ.get("FILE_PORTAL_PORT", "6902"))
MAX_UPLOAD_BYTES = int(os.environ.get("MAX_UPLOAD_BYTES", str(1024 * 1024 * 1024)))
PREVIEW_EXTS = {".pdb", ".pdbqt", ".gro", ".xyz"}
VIEWER_HTML = Path(
    os.environ.get("VIEWER_HTML", str(Path(__file__).with_name("viewer.html")))
)

PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>sid-bio-linux File Channel</title>
  <link rel="icon" type="image/png" href="../favicon.png">
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; background: #111; color: #eee; max-width: 780px; margin: 2rem auto; padding: 0 1rem; }}
    .top {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.4rem; }}
    h1 {{ font-size: 1.35rem; margin: 0; }}
    .sub {{ color: #9aa0a6; font-size: 0.9rem; margin-bottom: 1.25rem; }}
    .card {{ background: #1b1b1b; border: 1px solid #303030; border-radius: 10px; padding: 1.2rem; margin-bottom: 1.25rem; }}
    input[type=file] {{ color: #ccc; }}
    button, .btn {{ background: #2d7ff9; color: #fff; border: 0; border-radius: 6px; padding: 0.45rem 0.9rem; cursor: pointer; font-weight: 600; text-decoration: none; font-size: 0.9rem; }}
    button.del {{ background: #b93838; padding: 0.25rem 0.55rem; font-size: 0.8rem; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.92rem; }}
    th, td {{ text-align: left; padding: 0.5rem 0.4rem; border-bottom: 1px solid #2b2b2b; }}
    a {{ color: #6ea8fe; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    code {{ background: #262626; padding: 0.15rem 0.35rem; border-radius: 4px; }}
  </style>
</head>
<body>
  <div class="top">
    <h1>sid-bio-linux File Channel</h1>
    <div style="display:flex;gap:0.5rem;">
      <a class="btn" href="viewer" style="background:#232a38;border:1px solid #384256;">3D Viewer (WebGL2)</a>
      <a class="btn" href="../">Back to Desktop</a>
    </div>
  </div>
  <div class="sub">
    Files uploaded here are saved directly to <code>/workspace/files</code> inside Linux (and <code>files/</code> on your host).
    Any extra folder configured via <code>PROJECTS_DIR</code> is mounted at <code>/workspace/projects</code>.
  </div>
  <div class="card">
    <form action="upload" method="post" enctype="multipart/form-data">
      <input type="file" name="files" multiple required>
      <button type="submit">Upload to Linux</button>
    </form>
  </div>
  <div class="card">
    <strong>Files in <code>/workspace/files</code></strong>
    <table>
      <thead><tr><th>Name</th><th>Size</th><th>Actions</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
  </div>
</body>
</html>
"""


def human_size(num: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024:
            return f"{num:.0f} {unit}" if unit == "B" else f"{num:.1f} {unit}"
        num /= 1024
    return f"{num:.1f} TB"


def safe_target(raw_name: str, base_dir: Path | None = None) -> Path | None:
    """Resolve a single filename strictly inside base_dir (rejecting traversal/control chars)."""
    root = (base_dir or FILES_DIR).resolve()
    clean = Path(raw_name.replace("\\", "/")).name.strip()
    if not clean or clean in {".", ".."} or any(ord(ch) < 32 for ch in clean):
        return None
    target = (root / clean).resolve()
    if target.parent != root:
        return None
    return target


def content_disposition(filename: str) -> str:
    """Build an RFC 5987 Content-Disposition attachment header safe against header injection."""
    ascii_name = "".join(
        ch if 32 <= ord(ch) < 127 and ch not in '"\\' else "_" for ch in filename
    ) or "download"
    utf8_name = urllib.parse.quote(filename, safe="")
    return f'attachment; filename="{ascii_name}"; filename*=UTF-8\'\'{utf8_name}'


class FilePortalHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_HEAD(self):
        self._handle_get(head_only=True)

    def do_GET(self):
        self._handle_get(head_only=False)

    def _handle_get(self, head_only: bool):
        FILES_DIR.mkdir(parents=True, exist_ok=True)
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path in ("/", ""):
            items = sorted(
                (p for p in FILES_DIR.iterdir() if p.is_file() and not p.name.startswith(".")),
                key=lambda p: p.name.lower(),
            )
            rows = []
            for p in items:
                qname = urllib.parse.quote(p.name)
                ename = html.escape(p.name)
                size = human_size(p.stat().st_size)
                preview_link = (
                    f"<a class='btn' href='viewer?file={qname}' "
                    f"style='padding:0.22rem 0.5rem;font-size:0.8rem;margin-right:0.35rem;"
                    f"background:#232a38;border:1px solid #384256;'>3D</a>"
                    if p.suffix.lower() in PREVIEW_EXTS
                    else ""
                )
                rows.append(
                    f"<tr><td><a href='download/{qname}'>{ename}</a></td>"
                    f"<td>{size}</td>"
                    f"<td>{preview_link}<form action='delete' method='post' style='display:inline'>"
                    f"<input type='hidden' name='name' value='{ename}'>"
                    f"<button class='del' type='submit'>Delete</button></form></td></tr>"
                )
            body = PAGE_TEMPLATE.format(
                rows="".join(rows) or "<tr><td colspan='3'>No files yet.</td></tr>"
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if not head_only:
                self.wfile.write(body)
            return

        if parsed.path == "/list":
            items = sorted(
                (p for p in FILES_DIR.iterdir() if p.is_file() and not p.name.startswith(".")),
                key=lambda p: p.name.lower(),
            )
            payload = json.dumps(
                {
                    "files": [
                        {
                            "name": p.name,
                            "bytes": p.stat().st_size,
                            "size": human_size(p.stat().st_size),
                            "previewable": p.suffix.lower() in PREVIEW_EXTS,
                        }
                        for p in items
                    ]
                }
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            if not head_only:
                self.wfile.write(payload)
            return

        if parsed.path == "/viewer":
            if not VIEWER_HTML.is_file():
                self.send_error(404, "Viewer not found")
                return
            body = VIEWER_HTML.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if not head_only:
                self.wfile.write(body)
            return

        if parsed.path.startswith("/download/"):
            rel = urllib.parse.unquote(parsed.path[len("/download/"):])
            target = safe_target(rel)
            if not target or not target.is_file():
                self.send_error(404, "File not found")
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", content_disposition(target.name))
            self.send_header("Content-Length", str(target.stat().st_size))
            self.end_headers()
            if head_only:
                return
            try:
                with target.open("rb") as f:
                    while chunk := f.read(65536):
                        self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass
            return

        self.send_error(404)

    def do_POST(self):
        parsed_path = urllib.parse.urlparse(self.path).path
        if parsed_path not in ("/upload", "/delete"):
            self.send_error(405)
            return

        FILES_DIR.mkdir(parents=True, exist_ok=True)
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_error(400, "Invalid Content-Length")
            return
        if length <= 0:
            self.redirect_home()
            return
        if length > MAX_UPLOAD_BYTES:
            self.send_error(413, "Upload exceeds maximum allowed size")
            return
        body = self.rfile.read(length)

        if parsed_path == "/upload":
            ctype = self.headers.get("Content-Type", "")
            raw_msg = f"Content-Type: {ctype}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8") + body
            msg = BytesParser(policy=default).parsebytes(raw_msg)
            saved: list[str] = []
            if msg.is_multipart():
                for part in msg.iter_parts():
                    filename = part.get_filename()
                    if not filename:
                        continue
                    target = safe_target(filename)
                    if target:
                        payload = part.get_payload(decode=True) or b""
                        tmp_path = None
                        try:
                            with tempfile.NamedTemporaryFile(
                                dir=FILES_DIR, prefix=".upload-", delete=False
                            ) as tmp:
                                tmp.write(payload)
                                tmp_path = Path(tmp.name)
                            os.replace(tmp_path, target)
                            saved.append(target.name)
                        finally:
                            if tmp_path is not None and tmp_path.exists():
                                tmp_path.unlink(missing_ok=True)
            wants_json = (
                self.headers.get("X-Requested-With", "").lower() == "fetch"
                or "application/json" in self.headers.get("Accept", "").lower()
            )
            if wants_json:
                resp = json.dumps({"ok": True, "files": saved}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(resp)))
                self.end_headers()
                self.wfile.write(resp)
                return
            self.redirect_home()
            return

        if parsed_path == "/delete":
            form = urllib.parse.parse_qs(body.decode("utf-8", errors="ignore"))
            for name in form.get("name", []):
                target = safe_target(name)
                if target and target.is_file():
                    target.unlink()
            self.redirect_home()
            return

    def redirect_home(self):
        self.send_response(303)
        self.send_header("Location", "/files/")
        self.end_headers()


if __name__ == "__main__":
    FILES_DIR.mkdir(parents=True, exist_ok=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), FilePortalHandler).serve_forever()
