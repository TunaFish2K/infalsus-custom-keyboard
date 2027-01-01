#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

echo "[1/4] Building KiCad project & running automated DRC..."
python3 eda/generate_kicad.py

echo "[2/4] Building 0-support solid CAD STLs (Compact / Palm-Rest / 16.5-deg Dual-PEI Mini-Slope)..."
uv run --with manifold3d --with numpy python3 cad/generate_cad.py

echo "[3/4] Refreshing standalone offline 3D assembly preview..."
python3 cad/build_assembly_html.py

echo "[4/4] Syncing Web 3D Studio single-source assets (STLs + GLBs + PCB silkscreen)..."
uv run --with manifold3d --with numpy --with trimesh --with pillow python3 web/scripts/build_assets.py

echo ""
echo "Build & sync complete! Final artifacts in ./dist/ and ./web/public/:"
ls -lh dist/eda/infalsus_6k_kicad.zip dist/stl/*.stl docs/preview/assembly_3d.html web/public/stl/*.stl
