# Security Policy

## Scope & Design
`bio-linux-docker` is intended for **local single-user workstation use**:
- Port `3000` binds strictly to `127.0.0.1` by default (`127.0.0.1:${BIO_LINUX_PORT:-3000}:3000`).
- KasmVNC runs with local authentication disabled because it is bound behind localhost-only `nginx` on `127.0.0.1`. **Do not expose port `3000` directly to untrusted networks or the public internet.**
- `root/scripts/file_portal.py` restricts reads/writes/deletes to `/workspace/files`, sanitizes `Content-Disposition` headers, and enforces `MAX_UPLOAD_BYTES`.

## Reporting a Vulnerability
If you find a security issue (such as path traversal, container escape, or unsafe defaults), please open a private security advisory on GitHub or open an issue without posting sensitive exploit payloads for third-party environments.
