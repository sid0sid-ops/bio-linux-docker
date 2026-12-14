import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "root" / "scripts"))
import patch_www  # noqa: E402


class PatchWwwTests(unittest.TestCase):
    def test_patches_html_and_js_and_copies_favicon(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            www = root / "www"
            assets = www / "assets"
            assets.mkdir(parents=True)

            icon = root / "vmd.png"
            icon.write_bytes(b"png-bytes")
            (assets / "368_kasm_logo_only_abc.png").write_bytes(b"old-logo")

            html_in = (
                '<!doctype html><html><head><meta charset="utf-8">'
                "<title>KasmVNC</title>"
                '<link rel="icon" href="assets/368_kasm_logo_only_abc.png">'
                "</head><body>"
                '<h1 class="noVNC_logo">Logo</h1>'
                "<p>KasmVNC encountered an error:</p>"
                "<label>Enable KasmVNC Keyboard Shortcuts</label>"
                "</body></html>"
            )
            (www / "index.html").write_text(html_in, encoding="utf-8")

            js_in = (
                'const Sx="KasmVNC";'
                'document.title=n.detail.name+" - "+Sx;'
                'rr("Connected (unencrypted) to ");'
                'identify(n){Al("1")}'
            )
            (assets / "ui-123.js").write_text(js_in, encoding="utf-8")

            stderr_buf = io.StringIO()
            with redirect_stderr(stderr_buf):
                patch_www.patch_www(www, icon)

            self.assertEqual(stderr_buf.getvalue(), "")
            self.assertTrue((www / "favicon.png").is_file())
            self.assertFalse((assets / "368_kasm_logo_only_abc.png").exists())

            html_out = (www / "index.html").read_text(encoding="utf-8")
            self.assertIn("<title>sid-bio-linux</title>", html_out)
            self.assertIn("Upload / Files", html_out)
            self.assertNotIn("3D Viewer", html_out)
            self.assertIn("Pause Display", html_out)
            self.assertIn("bio-ux.js", html_out)
            self.assertIn("Desktop encountered an error:", html_out)
            self.assertNotIn("368_kasm_logo_only_", html_out)

            js_out = (assets / "ui-123.js").read_text(encoding="utf-8")
            self.assertIn('const Sx="sid-bio-linux"', js_out)
            self.assertIn('document.title="sid-bio-linux"', js_out)
            self.assertIn('rr("Connected to ")', js_out)
            self.assertIn("identify(n){}", js_out)

    def test_warns_when_expected_files_missing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            www = Path(tmpdir) / "www"
            (www / "assets").mkdir(parents=True)
            stderr_buf = io.StringIO()
            with redirect_stderr(stderr_buf):
                patch_www.patch_www(www, Path(tmpdir) / "missing.png")
            warnings = stderr_buf.getvalue()
            self.assertIn("DNA icon not found", warnings)
            self.assertIn("no index.html or vnc.html found", warnings)
            self.assertIn("no ui-*.js bundles found", warnings)


if __name__ == "__main__":
    unittest.main()
