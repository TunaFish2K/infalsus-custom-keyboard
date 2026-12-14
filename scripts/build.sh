#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

echo "[1/3] Building KiCad project & running automated DRC..."
python3 eda/generate_kicad.py

echo "[2/3] Building 0-support solid CAD STLs..."
uv run --with manifold3d --with numpy python3 cad/generate_cad.py

echo "[3/3] Refreshing interactive 3D assembly preview..."
python3 cad/build_assembly_html.py

echo ""
echo "Build complete! Final artifacts in ./dist/:"
ls -lh dist/eda/infalsus_6k_kicad.zip dist/stl/*.stl docs/preview/assembly_3d.html
