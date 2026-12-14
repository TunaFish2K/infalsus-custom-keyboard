.PHONY: all eda cad preview clean

all: eda cad preview

# Build KiCad 7/8 project + EasyEDA Pro import ZIP + automated DRC check -> dist/eda/
eda:
	python3 eda/generate_kicad.py

# Build watertight 0-support STLs (Compact 3-part & Palm-Rest 4-part) -> dist/stl/
cad:
	uv run --with manifold3d --with numpy python3 cad/generate_cad.py

# Refresh interactive 3D assembly preview HTML -> docs/preview/assembly_3d.html
preview: cad
	python3 cad/build_assembly_html.py

clean:
	rm -rf dist
