import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "root" / "scripts"))
import file_portal  # noqa: E402


class _FakeSocket:
    def __init__(self, raw_request: bytes):
        self._rfile = io.BytesIO(raw_request)
        self._wfile = io.BytesIO()

    def makefile(self, mode: str, *args, **kwargs):
        if "r" in mode:
            return self._rfile
        return self._wfile

    def sendall(self, data: bytes):
        self._wfile.write(data)

    def close(self):
        pass

    @property
    def response_bytes(self) -> bytes:
        return self._wfile.getvalue()


def _dispatch(raw_request: bytes) -> tuple[int, dict[str, str], bytes]:
    sock = _FakeSocket(raw_request)
    file_portal.FilePortalHandler(sock, ("127.0.0.1", 12345), None)
    raw_resp = sock.response_bytes
    head, _, body = raw_resp.partition(b"\r\n\r\n")
    lines = head.decode("latin-1").split("\r\n")
    status = int(lines[0].split(" ", 2)[1])
    headers = {}
    for line in lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    return status, headers, body


class FilePortalUnitTests(unittest.TestCase):
    def test_safe_target_blocks_traversal_and_control_chars(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir).resolve()
            self.assertEqual(file_portal.safe_target("protein.pdb", base), base / "protein.pdb")
            self.assertEqual(file_portal.safe_target("../evil.pdb", base), base / "evil.pdb")
            self.assertIsNone(file_portal.safe_target("", base))
            self.assertIsNone(file_portal.safe_target(".", base))
            self.assertIsNone(file_portal.safe_target("..", base))
            self.assertIsNone(file_portal.safe_target("bad\r\nname.pdb", base))

    def test_content_disposition_sanitizes_quotes_and_encodes_utf8(self):
        header = file_portal.content_disposition('my "protein" β.pdb')
        self.assertIn('filename="my _protein_ _.pdb"', header)
        self.assertIn("filename*=UTF-8''", header)
        self.assertNotIn("\r", header)
        self.assertNotIn("\n", header)


class FilePortalHTTPTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.files_dir = Path(self.tmpdir.name).resolve()
        self.orig_files_dir = file_portal.FILES_DIR
        self.orig_max_upload = file_portal.MAX_UPLOAD_BYTES
        file_portal.FILES_DIR = self.files_dir
        file_portal.MAX_UPLOAD_BYTES = 1024

    def tearDown(self):
        file_portal.FILES_DIR = self.orig_files_dir
        file_portal.MAX_UPLOAD_BYTES = self.orig_max_upload
        self.tmpdir.cleanup()

    def test_upload_list_download_and_delete(self):
        boundary = "----TestBoundary123"
        body = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="files"; filename="ligand.pdbqt"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n"
            "ATOM      1  C   LIG     1       0.000   0.000   0.000\n"
            f"\r\n--{boundary}--\r\n"
        ).encode("utf-8")
        req = (
            f"POST /upload HTTP/1.1\r\n"
            f"Host: 127.0.0.1\r\n"
            f"Content-Type: multipart/form-data; boundary={boundary}\r\n"
            f"Content-Length: {len(body)}\r\n\r\n"
        ).encode("latin-1") + body

        status, headers, _ = _dispatch(req)
        self.assertEqual(status, 303)
        self.assertEqual(headers.get("location"), "/files/")
        self.assertTrue((self.files_dir / "ligand.pdbqt").is_file())

        status, _, page = _dispatch(b"GET / HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertIn("ligand.pdbqt", page.decode("utf-8"))

        status, headers, dl_body = _dispatch(
            b"GET /download/ligand.pdbqt HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n"
        )
        self.assertEqual(status, 200)
        self.assertIn(b"ATOM", dl_body)
        self.assertIn("attachment;", headers.get("content-disposition", ""))

        del_body = b"name=ligand.pdbqt"
        del_req = (
            f"POST /delete HTTP/1.1\r\n"
            f"Host: 127.0.0.1\r\n"
            f"Content-Type: application/x-www-form-urlencoded\r\n"
            f"Content-Length: {len(del_body)}\r\n\r\n"
        ).encode("latin-1") + del_body
        status, _, _ = _dispatch(del_req)
        self.assertEqual(status, 303)
        self.assertFalse((self.files_dir / "ligand.pdbqt").exists())

    def test_fetch_upload_list_and_viewer(self):
        boundary = "----FetchBoundary"
        body = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="files"; filename="prot.gro"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n"
            "title\n1\n    1GLY      CA    1   0.100   0.200   0.300\n   1.0 1.0 1.0\n"
            f"\r\n--{boundary}--\r\n"
        ).encode("utf-8")
        req = (
            f"POST /upload HTTP/1.1\r\n"
            f"Host: 127.0.0.1\r\n"
            f"X-Requested-With: fetch\r\n"
            f"Content-Type: multipart/form-data; boundary={boundary}\r\n"
            f"Content-Length: {len(body)}\r\n\r\n"
        ).encode("latin-1") + body

        status, _, resp_body = _dispatch(req)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(resp_body.decode("utf-8")), {"ok": True, "files": ["prot.gro"]})

        status, _, list_body = _dispatch(b"GET /list HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
        self.assertEqual(status, 200)
        listed = json.loads(list_body.decode("utf-8"))["files"]
        self.assertEqual(listed[0]["name"], "prot.gro")
        self.assertTrue(listed[0]["previewable"])

        status, _, viewer_body = _dispatch(b"GET /viewer HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertIn("webgl2", viewer_body.decode("utf-8"))

        status, headers, head_body = _dispatch(b"HEAD /viewer HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
        self.assertEqual(status, 200)
        self.assertGreater(int(headers.get("content-length", "0")), 0)
        self.assertEqual(head_body, b"")

    def test_oversized_and_invalid_content_length(self):
        oversized_req = (
            b"POST /upload HTTP/1.1\r\n"
            b"Host: 127.0.0.1\r\n"
            b"Content-Type: multipart/form-data; boundary=abc\r\n"
            b"Content-Length: 2048\r\n\r\n"
        )
        status, _, _ = _dispatch(oversized_req)
        self.assertEqual(status, 413)

        bad_len_req = (
            b"POST /upload HTTP/1.1\r\n"
            b"Host: 127.0.0.1\r\n"
            b"Content-Length: not-a-number\r\n\r\n"
        )
        status, _, _ = _dispatch(bad_len_req)
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
