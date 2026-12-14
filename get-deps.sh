#!/usr/bin/env bash
set -euo pipefail

KASMVNC_VERSION="${KASMVNC_VERSION:-1.5.2}"
FORCE=0
if [ "${1:-}" = "--force" ]; then
  FORCE=1
fi

mkdir -p installers

if [ "$FORCE" -eq 1 ] || [ ! -s installers/kasmvnc.deb ]; then
  echo "Downloading KasmVNC ${KASMVNC_VERSION} (Ubuntu Jammy amd64)..."
  curl -4 -fSL -o installers/kasmvnc.deb \
    "https://github.com/kasmtech/KasmVNC/releases/download/v${KASMVNC_VERSION}/kasmvncserver_ubuntu_jammy_${KASMVNC_VERSION}_amd64.deb"
else
  echo "Using existing installers/kasmvnc.deb (pass --force to re-download)"
fi

if [ "$FORCE" -eq 1 ] || [ ! -x installers/micromamba ]; then
  echo "Downloading static micromamba (linux-64)..."
  curl -4 -fSL https://micro.mamba.pm/api/micromamba/linux-64/latest \
    | tar -xj -C installers --strip-components=1 bin/micromamba
  chmod +x installers/micromamba
else
  echo "Using existing installers/micromamba (pass --force to re-download)"
fi

echo ""
echo "Status of manual licensed tool archives in installers/:"
for pkg in mgltools_x86_64Linux2_1.5.7p1.tar.gz vmd.tar.gz; do
  if [ -s "installers/${pkg}" ]; then
    echo "  [OK] installers/${pkg}"
  else
    echo "  [MISSING] installers/${pkg}"
  fi
done
echo ""
echo "Manual download links (if missing):"
echo "  1. installers/mgltools_x86_64Linux2_1.5.7p1.tar.gz  (https://ccsb.scripps.edu/mgltools/downloads/)"
echo "  2. installers/vmd.tar.gz                           (Linux 64-bit OpenGL tarball from UIUC VMD, renamed to vmd.tar.gz)"
echo ""
echo "Then build & start manually:"
echo "  docker compose up -d --build"
