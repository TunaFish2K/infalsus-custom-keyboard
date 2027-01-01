.PHONY: all eda cad preview web-assets web clean

all: eda cad preview web-assets

# Build KiCad 7/8 project + EasyEDA Pro import ZIP + automated DRC check -> dist/eda/
eda:
	python3 eda/generate_kicad.py

# Build watertight 0-support STLs (Compact / 0-deg Palm-Rest / 16.5-deg Dual-PEI Mini-Slope) -> dist/stl/
cad:
	uv run --with manifold3d --with numpy python3 cad/generate_cad.py

# Refresh standalone offline interactive 3D assembly preview HTML -> docs/preview/assembly_3d.html
preview: cad
	python3 cad/build_assembly_html.py

# Sync all single-source STLs, GLB models (incl. real PCB U-notch/PTH), and silkscreen textures -> web/public/
web-assets: eda cad
	uv run --with manifold3d --with numpy --with trimesh --with pillow python3 web/scripts/build_assets.py

# Build full React + Three.js + Manifold WASM 3D Studio -> web/dist/
web: web-assets
	cd web && npm run build

clean:
	rm -rf dist
