# AGENTS.md — AI Coding Agent Guide for `sid_Docker`

This file gives AI coding agents and contributors the context, constraints, and verification commands needed to work safely and effectively in `sid_Docker`.

## Project Goal
`sid_Docker` is a slim, manual-start (`restart: "no"`) **Ubuntu 22.04 (`linux/amd64`) bioinformatics GUI workstation** built primarily for Apple Silicon Macs (via Docker Desktop Rosetta) and `x86_64` hosts. It runs **VMD 2.0.0**, **AutoDockTools 1.5.7 (MGLTools)**, **micromamba**, **XFCE**, **KasmVNC**, and a single-port **nginx + Python file portal** on `127.0.0.1:3000`.

## Repository Map
- `Dockerfile` — Multi-step `ubuntu:22.04` image build (`linux/amd64`, bind-mounted `installers/`, `nginx-light`, `HEALTHCHECK`).
- `docker-compose.yml` — Service definition (`bio-linux`), localhost port `127.0.0.1:${BIO_LINUX_PORT:-3000}:3000`, `shm_size`, and persistent bind mounts (`./files`, `./workspace`, `./config`, `./envs`, `${PROJECTS_DIR:-./projects}`).
- `get-deps.sh` — Downloads KasmVNC `.deb` and static `micromamba` into `installers/` and checks for manual VMD/MGLTools tarballs.
- `scripts/smoke-test.sh` — Verifies installed tools and the live `/files/` endpoint inside a running container.
- `root/nginx.conf` — Single-port reverse proxy (`/` → KasmVNC `:6901`, `/files/` → `file_portal.py :6902`).
- `root/kasmvnc.yaml` — KasmVNC server config (`127.0.0.1:6901`).
- `root/scripts/entrypoint.sh` — Container startup script (directory prep, `file_portal.py`, `Xkasmvnc`, `startxfce4`, `nginx`).
- `root/scripts/file_portal.py` — Minimal stdlib HTTP upload/download/delete portal for `/workspace/files`.
- `root/scripts/patch_www.py` — Patches KasmVNC web UI assets for single-display mode, DNA favicon, and `/files/` sidebar button.
- `root/scripts/clean-desktop.sh` — XFCE autostart tweaks (black background, macOS Option/Alt click fix, `PS1`).
- `tests/` — Standard-library `unittest` suite for `file_portal.py` and `patch_www.py`.

## Design Constraints (Do Not Violate)
1. **Keep the image slim**: Do not add Node.js, Docker-in-Docker, heavy desktop suites, or background daemons. Prefer `--no-install-recommends` and clean up `/var/lib/apt/lists/*`.
2. **Respect licensed binaries**: `installers/vmd.tar.gz` and `installers/mgltools_x86_64Linux2_1.5.7p1.tar.gz` are gitignored and must never be committed or downloaded automatically without license acceptance.
3. **Preserve `linux/amd64` compatibility**: Legacy VMD and MGLTools binaries require `x86_64` `glibc`.
4. **Localhost security**: Keep default bindings on `127.0.0.1` unless explicitly configured otherwise.
5. **Keep `.dockerignore` updated**: Exclude repo docs, CI, and test files from the Docker build context.

## Verification Commands
Run these checks before opening or merging a Pull Request:
```bash
python3 -m py_compile root/scripts/file_portal.py root/scripts/patch_www.py
python3 -m unittest discover -s tests -v
bash -n get-deps.sh scripts/smoke-test.sh root/scripts/entrypoint.sh root/scripts/clean-desktop.sh
docker compose config -q
```
If `shellcheck` and `hadolint` are installed locally, also run:
```bash
shellcheck get-deps.sh scripts/smoke-test.sh root/scripts/entrypoint.sh root/scripts/clean-desktop.sh
hadolint --ignore DL3008 --ignore DL3003 --ignore DL3029 Dockerfile
```

## Pull Request Workflow
- Create a feature branch from `main` (never push directly to `main`).
- Open a PR against `main`, ensure `.github/workflows/ci.yml` (`lint-and-test`) passes, and merge cleanly.
