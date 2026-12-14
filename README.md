# bio-linux-docker (Bio-Linux Workstation) 🧬

[![CI](https://github.com/sid0sid-ops/bio-linux-docker/actions/workflows/ci.yml/badge.svg)](https://github.com/sid0sid-ops/bio-linux-docker/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-linux%2Famd64%20(Rosetta%20%26%20x86__64)-lightgrey.svg)](#prerequisites)

A slim, modular, manual-start (`restart: "no"`) **Ubuntu 22.04 (`linux/amd64`) Linux GUI workstation** built for **Apple Silicon Macs (M1/M2/M3/M4 via Rosetta)** and x86_64 Linux/Windows hosts.

Designed specifically as a lightweight Linux environment (`~1.59 GB` on disk / `371 MB` compressed content) for GUI and x86_64-only bioinformatics applications (**VMD 2.0.0** and **AutoDockTools 1.5.7**), plus clean isolated testing and removal of any other Linux bioinformatics tools—while fast native CLI tools like **AutoDock Vina** can continue running directly on your Mac.

---

## ⚡ Key Highlights

* **Ultra-Slim Image (`~1.59 GB` vs `4.81 GB`)**: Built directly from `ubuntu:22.04` + standalone **KasmVNC 1.5.2** + minimal XFCE (no Docker-in-Docker, no Node.js, no extra CLI bloat). Bind-mounted installers and MGLTools `-d` installs keep wasted layers out of the final image.
* **MacBook Air Fanless & Manual Control (`restart: "no"`)**: Zero auto-start on boot, zero background auto-updates. Pure black XFCE backdrop, disabled compositing, `LP_NUM_THREADS=2`, `-FrameRate 30 -CompareFB 1`, and **Pause Display / Auto-pause hidden tab** keep VNC CPU and battery drain minimal.
* **Drop-Anywhere Upload & File Channel (`/files/`)**: Drag and drop `.pdb`, `.pdbqt`, `.gro`, `.trr`, `.sdf` files directly onto the desktop canvas (with live progress toast) or manage them at `http://127.0.0.1:3000/files/`.
* **Hardware WebGL2 3D Preview (`/files/viewer`)**: Rotate and inspect `.pdb`, `.pdbqt`, `.gro`, and `.xyz` structures at 60fps on your host GPU via WebGL2 without launching X11 software OpenGL.
* **Install, Test & Delete Any Linux Tool Cleanly**:
  * Use **`micromamba`** (pre-installed, persistent under `./envs/`) for 1-command isolated installs and zero-trace deletions.
  * Or use passwordless **`sudo apt`** / manual installs inside the container, and reset the OS cleanly back to **Ubuntu + VMD + ADT** anytime via `docker compose down && docker compose up -d`.
* **Localhost-Only Security**: Single port `3000` binds strictly to `127.0.0.1`.

---

## 📦 Installed Tools & Ports

| Component / Port | Version / URL | Purpose | Launch |
| :--- | :--- | :--- | :--- |
| **AutoDockTools (ADT)** | `1.5.7` (MGLTools) | Docking preparation & analysis GUI | Applications Menu → `AutoDockTools (ADT)` or `adt` |
| **VMD** | `2.0.0` (LINUXAMD64) | Molecular visualization & trajectory analysis | Applications Menu → `VMD` or `vmd` |
| **micromamba** | `2.10.0` | Isolated Conda/Bioconda env manager | Terminal → `micromamba` |
| **Linux Desktop** | `http://127.0.0.1:3000` | Lightweight XFCE desktop in browser | Open in browser (no login required) |
| **File Upload/Download Channel** | `http://127.0.0.1:3000/files/` | Upload `.pdb`/data files or download results | Sidebar **Upload / Files** button or drop onto desktop |
| **3D Molecular Preview (WebGL2)** | `http://127.0.0.1:3000/files/viewer` | Hardware-GPU 3D preview of `.pdb`/`.gro`/`.xyz` | Sidebar **3D Viewer** button or `3D` link in `/files/` |

> **Why `platform: linux/amd64` + `ubuntu:22.04`?**
> Legacy prebuilt Linux bioinformatics binaries (MGLTools 1.5.7 and VMD 2.0.0) target `x86_64` `glibc`. Ubuntu 22.04 (`~32 MB` compressed) is smaller than Arch Linux (`~400+ MB`), provides standard `glibc` compatibility (unlike Alpine `musl`), and runs fast under Rosetta on Apple Silicon.

---

## 📋 Prerequisites

* **Docker Desktop** installed on macOS, Linux, or Windows.
  * *Apple Silicon (M1/M2/M3/M4)*: In **Docker Desktop → Settings → General**, enable **"Use Rosetta for x86_64/amd64 emulation on Apple Silicon"**.
* **Docker Compose V2** (`docker compose`).

---

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/sid0sid-ops/bio-linux-docker.git
cd bio-linux-docker
```

### 2. Fetch Dependencies & Add Licensed Tool Archives
Run the helper script to download KasmVNC (`2.5 MB`) and static `micromamba` into `installers/`:
```bash
./get-deps.sh
```

Then download the two official Linux x86_64 archives and place them inside `installers/`:
1. **MGLTools 1.5.7 (Linux 64-bit)**: Download `mgltools_x86_64Linux2_1.5.7p1.tar.gz` from the [Scripps MGLTools Downloads Page](https://ccsb.scripps.edu/mgltools/downloads/).
2. **VMD 2.0.0 (Linux 64-bit OpenGL)**: Download from the [UIUC VMD Download Page](https://www.ks.uiuc.edu/Development/Download/download.cgi?PackageName=VMD) and rename it to `installers/vmd.tar.gz`.

### 3. (Optional) Customize Paths, Port, or Timezone via `.env`
Copy `.env.example` to `.env` (gitignored) to mount an existing host directory at `/workspace/projects` or customize `BIO_LINUX_PORT`, `TZ`, or `SHM_SIZE`:
```bash
cp .env.example .env
# Edit .env, e.g. PROJECTS_DIR=/path/to/your/projects
```

### 4. Build & Start Manually
```bash
docker compose up -d --build
```

> **Open-source Base Package (GHCR):** Tag releases publish the license-safe `base` stage (Ubuntu 22.04 + XFCE + KasmVNC + `micromamba` + `/files/` portal, **without** VMD or MGLTools) to `ghcr.io/sid0sid-ops/bio-linux-docker:base` so you can also build on top of it cleanly without redistributing licensed tarballs.

Open:
* **Linux Desktop**: `http://127.0.0.1:3000`
* **File Upload/Download Portal**: `http://127.0.0.1:3000/files/` (or click **Upload / Files** in the desktop sidebar)

---

## 📂 File Sharing & Workspace Layout

| Host Path | Container Path | Purpose |
| :--- | :--- | :--- |
| `./files` | `/workspace/files` | Dropzone & browser upload/download target |
| `${PROJECTS_DIR:-./projects}` | `/workspace/projects` | Your host projects/coursework directory |
| `./workspace` | `/workspace/scratch` | Scratch space for temporary experiments |
| `./config` | `/config` | Persistent Linux `$HOME` & XFCE settings |
| `./envs` | `/opt/mamba/envs` | Persistent `micromamba` environments |

---

## 🧪 Installing, Testing & Deleting Other Linux Tools

### Method 1: Isolated `micromamba` Environments (Recommended)
Install any Bioconda / Conda-forge tool (e.g., PyMOL, GROMACS, MDAnalysis, AmberTools) without touching Ubuntu system packages or MGLTools:

```bash
# Install into an isolated environment
micromamba create -n test_pymol -c conda-forge pymol-open-source
micromamba activate test_pymol
pymol

# Delete completely with zero trace
micromamba deactivate
micromamba env remove -n test_pymol
micromamba clean --all -y
```

### Method 2: `sudo apt` / Manual Linux Testing + Instant OS Reset
Test `.deb` packages or Ubuntu tools freely using passwordless `sudo`:

```bash
sudo apt update && sudo apt install -y <package>
```

To wipe all ad-hoc `apt` or `/usr/local` test installs and restore a clean **Ubuntu + VMD + ADT** system while preserving `/workspace` and `/config`:

```bash
docker compose down && docker compose up -d
```

---

## 🏗️ Architecture

```mermaid
flowchart LR
    Browser["Browser (127.0.0.1:3000)"] --> Nginx["nginx reverse proxy (:3000)"]
    Nginx -- "/" --> Kasm["Xkasmvnc (:6901) + XFCE + VMD / ADT"]
    Nginx -- "/files/" --> Portal["file_portal.py (:6902)"]
    Portal --> Files["/workspace/files (./files)"]
    Kasm --> Workspace["/workspace (./workspace, PROJECTS_DIR)"]
```

---

## 🔋 Daily Start / Stop (Manual Only)

```bash
# Start session
docker compose up -d

# Check container health & verify installed tools
docker compose ps
./scripts/smoke-test.sh

# Stop session when done (keeps container state; nothing auto-starts)
docker compose stop
```

On macOS, quit Docker Desktop (**Command + Q**) after stopping to free VM RAM and prevent background battery drain.

---

## 🛠️ MGLTools CLI & Troubleshooting

* **AutoDockTools CLI prep scripts** (`prepare_receptor4.py`, `prepare_ligand4.py`) are available on `PATH` inside the container via `pythonsh`:
  ```bash
  pythonsh /opt/mgltools/MGLToolsPckgs/AutoDockTools/Utilities24/prepare_ligand4.py -l ligand.pdb -o ligand.pdbqt
  ```
* **OpenGL / VMD rendering issues**: `docker-compose.yml` sets `LIBGL_ALWAYS_SOFTWARE=1` and `VMDSIMPLEGRAPHICS=1` for reliable software rendering over KasmVNC/Rosetta.
* **Port `3000` already in use**: Set `BIO_LINUX_PORT=3001` in `.env` and restart with `docker compose up -d`.

---

## 🤝 Contributing & License

* **Contributing**: See [CONTRIBUTING.md](CONTRIBUTING.md) for local checks and PR guidelines.
* **Security**: See [SECURITY.md](SECURITY.md) for local-only network assumptions and reporting guidelines.

Distributed under the [MIT License](LICENSE). MGLTools/AutoDockTools, VMD, KasmVNC, and Micromamba retain their respective academic and open-source licenses.
