#!/usr/bin/env python3
"""
In Falsus 6K+Esc Custom Rhythm Game Keyboard — KiCad 7/8 Complete Project Generator
Generates a ready-to-import KiCad project (compatible with both KiCad 7/8/9 and 嘉立创 EDA 专业版):
  - eda/infalsus_6k/infalsus_6k.kicad_pro
  - eda/infalsus_6k/infalsus_6k.kicad_sch
  - eda/infalsus_6k/infalsus_6k.kicad_pcb
  - eda/pcb_verification.svg (exact 1:1 visual check of all copper layers, drills, and silkscreen)

Also runs an automated geometric DRC + Netlist Connectivity check on the generated PCB!
"""

import math
import os
import uuid
import zipfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_ROOT = os.environ.get("EDA_OUT_DIR", os.path.join(REPO_ROOT, "dist", "eda"))
PROJ_DIR = os.path.join(OUT_ROOT, "infalsus_6k")
os.makedirs(PROJ_DIR, exist_ok=True)

U = 19.05

# KiCad PCB coordinate origin offset: place PCB top-left at (20.0, 20.0) so all coords are positive.
# Recall our CAD Cartesian spec:
#   PCB_X: -3.00 .. +136.50 (width = 139.50 mm)
#   PCB_Y_up: -51.00 .. +15.00 (height = 66.00 mm)
# Mapping from CAD (x_cad, y_up) to KiCad PCB (x_k, y_k) where +Y is DOWN:
#   x_k = x_cad + 23.00   (so x_cad=-3.00 -> x_k=20.00; x_cad=136.50 -> x_k=159.50)
#   y_k = 35.00 - y_up    (so y_up=+15.00 -> y_k=20.00; y_up=-51.00 -> y_k=86.00; ASDF y_up=0 -> y_k=35.00)
OX = 23.00
OY = 35.00

def to_kicad(x_cad, y_up):
    return (round(x_cad + OX, 4), round(OY - y_up, 4))

def uid():
    return str(uuid.uuid4())

# Board bounds in KiCad coordinates
BX0, BY0 = to_kicad(-3.00, 15.00)     # (20.00, 20.00)
BX1, BY1 = to_kicad(136.50, -51.00)   # (159.50, 86.00)
BR = 2.50

# Exact frozen switch coordinates (matching cad/generate_cad.py & preview_3d.html 100%)
SWITCHES = [
    # ref, label, net_name, net_id, gp_pin, x_cad, y_up, u_w, has_stab
    ("SW1", "LShift", "GP0_LSHIFT", 2, 0,  1.125 * U, -1.0 * U, 2.25, True),
    ("SW2", "A",      "GP1_A",      3, 1,  2.250 * U,  0.0 * U, 1.00, False),
    ("SW3", "S",      "GP2_S",      4, 2,  3.250 * U,  0.0 * U, 1.00, False),
    ("SW4", "D",      "GP3_D",      5, 3,  4.250 * U,  0.0 * U, 1.00, False),
    ("SW5", "F",      "GP4_F",      6, 4,  5.250 * U,  0.0 * U, 1.00, False),
    ("SW6", "Space",  "GP5_SPACE",  7, 5,  5.625 * U, -2.0 * U, 2.75, True),
]

ESC_CAD = (4.50, 6.00)   # SW7 (rotated 90° so 5mm span is X, 12.5mm span is Y -> >1.6mm margin to all edges!), net GP6_ESC (net_id=8)
RP_CAD  = (22.50, 2.45)  # U1 pin-array center (shifted -0.80mm vs v1 so real RP2040-Zero top edge sits flush at y_up=+15.00 -> y_k=20.00)
# Top-open U-notch milled directly into continuous Edge.Cuts beneath U1 (10.60 x 22.00 mm, R=1.20mm bottom corners):
#   - 100% open to top USB-C edge (y_k=20.00 -> 42.00) so USB-side underside protruding components (measured to y_k=22.44
#     from official Waveshare STEP!) and USB-C metal shield legs drop cleanly into open air with 0.00mm flat seating!
#   - Single continuous outer Edge.Cuts contour -> guaranteed milled on JLCPCB / EasyEDA Pro / KiCad with zero missed slots!
CUT_W, CUT_H = 10.60, 22.00
CUT_R = 1.20  # bottom inner corner fillet radius (standard 1.6/2.0mm PCB milling bit friendly)
_UX_K, _UY_K = to_kicad(RP_CAD[0], RP_CAD[1])
CUT_X0, CUT_X1 = round(_UX_K - CUT_W / 2.0, 4), round(_UX_K + CUT_W / 2.0, 4)  # 40.20 .. 50.80
CUT_Y0, CUT_Y1 = BY0, round(BY0 + CUT_H, 4)                                    # 20.00 .. 42.00

# Dual-purpose PTH oblong pad geometry for U1 (18 pins @ exact lx = ±7.62mm, 2.54mm pitch, Ø1.00mm drill):
#   - Centered standard thru_hole oval (zero offset quirks in EasyEDA Pro & KiCad!)
#   - Supports BOTH through-hole pin-header/bare-pin soldering AND castellated edge drag-soldering (+0.42mm past ±9.00 edge)
RP_PAD_LX = 7.62
RP_PAD_W, RP_PAD_H = 3.60, 1.65
RP_PAD_DRILL = 1.00

MOUNT_HOLES_CAD = [
    (4.50,    -5.00),
    (4.50,   -45.50),
    (68.00,  -47.00),
    (130.00, -19.05),
    (130.00,   8.00),
]

NETS = [
    (0, ""),
    (1, "GND"),
    (2, "GP0_LSHIFT"),
    (3, "GP1_A"),
    (4, "GP2_S"),
    (5, "GP3_D"),
    (6, "GP4_F"),
    (7, "GP5_SPACE"),
    (8, "GP6_ESC"),
]
NET_ID = {name: nid for nid, name in NETS}

# Deterministic UUIDs so .kicad_sch and .kicad_pcb share exact (path ...) links!
ROOT_UUID = "a1b2c3d4-1111-4000-8000-000000000001"
SYM_UUIDS = {
    "U1":  "a1b2c3d4-2222-4000-8000-000000000001",
    "SW1": "a1b2c3d4-2222-4000-8000-000000000011",
    "SW2": "a1b2c3d4-2222-4000-8000-000000000012",
    "SW3": "a1b2c3d4-2222-4000-8000-000000000013",
    "SW4": "a1b2c3d4-2222-4000-8000-000000000014",
    "SW5": "a1b2c3d4-2222-4000-8000-000000000015",
    "SW6": "a1b2c3d4-2222-4000-8000-000000000016",
    "SW7": "a1b2c3d4-2222-4000-8000-000000000017",
    "H1":  "a1b2c3d4-2222-4000-8000-000000000021",
    "H2":  "a1b2c3d4-2222-4000-8000-000000000022",
    "H3":  "a1b2c3d4-2222-4000-8000-000000000023",
    "H4":  "a1b2c3d4-2222-4000-8000-000000000024",
    "H5":  "a1b2c3d4-2222-4000-8000-000000000025",
}


# ===================== 1. KICAD PROJECT FILE (.kicad_pro) =====================
def write_kicad_pro():
    pro = """{
  "board": {
    "design_settings": {
      "defaults": {
        "board_outline_line_width": 0.1,
        "copper_line_width": 0.35,
        "copper_text_size_h": 1.5,
        "copper_text_size_v": 1.5,
        "silk_line_width": 0.15,
        "silk_text_size_h": 1.0,
        "silk_text_size_v": 1.0
      },
      "rules": {
        "min_clearance": 0.2,
        "min_copper_edge_clearance": 0.35,
        "min_hole_clearance": 0.25,
        "min_hole_to_hole": 0.25,
        "min_silk_clearance": 0.0,
        "min_track_width": 0.2,
        "min_via_annular_width": 0.15,
        "min_via_diameter": 0.9,
        "min_via_drill": 0.5
      }
    },
    "layer_presets": []
  },
  "meta": {
    "filename": "infalsus_6k.kicad_pro",
    "version": 1
  },
  "net_settings": {
    "classes": [
      {
        "clearance": 0.25,
        "name": "Default",
        "track_width": 0.35,
        "via_diameter": 1.0,
        "via_drill": 0.55
      }
    ]
  },
  "pcbnew": {
    "last_paths": {},
    "page_layout_descr_file": ""
  },
  "schematic": {
    "legacy_lib_dir": "",
    "legacy_lib_list": []
  },
  "sheets": [
    [
      "a1b2c3d4-1111-4000-8000-000000000001",
      "Root"
    ]
  ]
}
"""
    with open(os.path.join(PROJ_DIR, "infalsus_6k.kicad_pro"), "w", encoding="utf-8") as f:
        f.write(pro)


# ===================== 2. KICAD SCHEMATIC (.kicad_sch) =====================
def write_kicad_sch():
    # Clean, valid KiCad 7/8 schematic with embedded lib_symbols (zero external library dependency!)
    lines = []
    lines.append('(kicad_sch (version 20230121) (generator "infalsus_6k_gen")')
    lines.append('  (uuid "a1b2c3d4-1111-4000-8000-000000000001")')
    lines.append('  (paper "A4")')
    lines.append('  (title_block')
    lines.append('    (title "In Falsus 6K+Esc Custom Rhythm Keyboard")')
    lines.append('    (rev "2.0")')
    lines.append('    (comment 1 "RP2040-Zero Direct-Pin 7-Key (GP0..GP6) — Dual PTH/Castellated + Top-Open U-Notch")')
    lines.append('    (comment 2 "Standard MX 5-Pin Kailh Hotswap + 2u PCB Stabs (Clip/Screw) + 12x12x6mm Esc")')
    lines.append('  )')

    # Embedded lib_symbols: SW_Push, RP2040_Zero, power:GND
    lines.append('  (lib_symbols')
    # SW_Push
    lines.append('''    (symbol "Custom:SW_Push" (pin_numbers hide) (pin_names (offset 1.016) hide) (in_bom yes) (on_board yes)
      (property "Reference" "SW" (at 1.27 6.35 0) (effects (font (size 1.27 1.27)) (justify left)))
      (property "Value" "SW_Push" (at 0 -3.81 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 5.08 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "" (at 0 5.08 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "SW_Push_0_1"
        (circle (center -2.032 0) (radius 0.508) (stroke (width 0) (type default)) (fill (type none)))
        (polyline (pts (xy 0 1.27) (xy 0 3.048)) (stroke (width 0) (type default)) (fill (type none)))
        (polyline (pts (xy 2.54 1.27) (xy -2.54 1.27)) (stroke (width 0) (type default)) (fill (type none)))
        (circle (center 2.032 0) (radius 0.508) (stroke (width 0) (type default)) (fill (type none)))
      )
      (symbol "SW_Push_1_1"
        (pin passive line (at -5.08 0 0) (length 2.54) (name "1" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
        (pin passive line (at 5.08 0 180) (length 2.54) (name "2" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
      )
    )''')

    # Waveshare RP2040-Zero symbol (2x9 edge pins: left 1..9, right 23..15)
    left_pins = [
        ("1", "5V", "power_in"), ("2", "GND", "power_in"), ("3", "3V3", "power_out"),
        ("4", "GP29", "bidirectional"), ("5", "GP28", "bidirectional"), ("6", "GP27", "bidirectional"),
        ("7", "GP26", "bidirectional"), ("8", "GP15", "bidirectional"), ("9", "GP14", "bidirectional"),
    ]
    right_pins = [
        ("23", "GP0", "bidirectional"), ("22", "GP1", "bidirectional"), ("21", "GP2", "bidirectional"),
        ("20", "GP3", "bidirectional"), ("19", "GP4", "bidirectional"), ("18", "GP5", "bidirectional"),
        ("17", "GP6", "bidirectional"), ("16", "GP7", "bidirectional"), ("15", "GP8", "bidirectional"),
    ]
    lines.append('''    (symbol "Custom:RP2040_Zero" (in_bom yes) (on_board yes)
      (property "Reference" "U" (at -10.16 15.24 0) (effects (font (size 1.27 1.27)) (justify left)))
      (property "Value" "RP2040-Zero" (at -10.16 -15.24 0) (effects (font (size 1.27 1.27)) (justify left)))
      (property "Footprint" "Custom:Waveshare_RP2040_Zero" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "https://www.waveshare.com/wiki/RP2040-Zero" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "RP2040_Zero_0_1"
        (rectangle (start -10.16 12.7) (end 10.16 -12.7) (stroke (width 0.254) (type default)) (fill (type background)))
      )
      (symbol "RP2040_Zero_1_1"''')
    for idx, (pnum, pname, ptype) in enumerate(left_pins):
        py = round(10.16 - idx * 2.54, 4)
        lines.append(f'        (pin {ptype} line (at -12.7 {py} 0) (length 2.54) (name "{pname}" (effects (font (size 1.27 1.27)))) (number "{pnum}" (effects (font (size 1.27 1.27)))))')
    for idx, (pnum, pname, ptype) in enumerate(right_pins):
        py = round(10.16 - idx * 2.54, 4)
        lines.append(f'        (pin {ptype} line (at 12.7 {py} 180) (length 2.54) (name "{pname}" (effects (font (size 1.27 1.27)))) (number "{pnum}" (effects (font (size 1.27 1.27)))))')
    lines.append('      )\n    )')

    # GND Power Symbol
    lines.append('''    (symbol "power:GND" (power) (pin_names (offset 0)) (in_bom yes) (on_board yes)
      (property "Reference" "#PWR" (at 0 -6.35 0) (effects (font (size 1.27 1.27)) hide))
      (property "Value" "GND" (at 0 -3.81 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "GND_0_1"
        (polyline (pts (xy 0 0) (xy 0 -1.27) (xy 1.27 -1.27) (xy 0 -2.54) (xy -1.27 -1.27) (xy 0 -1.27)) (stroke (width 0) (type default)) (fill (type none)))
      )
      (symbol "GND_1_1"
        (pin power_in line (at 0 0 270) (length 0) (name "GND" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
      )
    )''')

    # Mounting Hole symbol (mechanical, no pins — keeps SCH & PCB component lists 1-to-1!)
    lines.append('''    (symbol "Custom:MountingHole" (in_bom no) (on_board yes)
      (property "Reference" "H" (at 0 2.54 0) (effects (font (size 1.27 1.27))))
      (property "Value" "M2_Hole" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "Custom:MountingHole_2.2mm_M2" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "MountingHole_0_1"
        (circle (center 0 0) (radius 1.27) (stroke (width 0.254) (type default)) (fill (type none)))
      )
    )''')
    lines.append('  )')  # end lib_symbols

    # Place U1 (RP2040-Zero) at (76.2, 88.9)
    ux, uy = 76.20, 88.90
    u1_pins_xml = "\n".join(f'    (pin "{pnum}" (uuid "{uid()}"))' for pnum, _, _ in (left_pins + right_pins))
    lines.append(f'''  (symbol (lib_id "Custom:RP2040_Zero") (at {ux} {uy} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no)
    (uuid "{SYM_UUIDS["U1"]}")
    (property "Reference" "U1" (at {ux-10.16} {uy-15.24} 0) (effects (font (size 1.27 1.27)) (justify left)))
    (property "Value" "RP2040-Zero" (at {ux-10.16} {uy+15.24} 0) (effects (font (size 1.27 1.27)) (justify left)))
    (property "Footprint" "Custom:Waveshare_RP2040_Zero" (at {ux} {uy} 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "https://www.waveshare.com/wiki/RP2040-Zero" (at {ux} {uy} 0) (effects (font (size 1.27 1.27)) hide))
{u1_pins_xml}
    (instances (project "infalsus_6k" (path "/{ROOT_UUID}" (reference "U1") (unit 1))))
  )''')

    # Connect U1 Pin 2 (GND, at ux-12.7, uy-7.62) to clean GND net label (avoids EasyEDA POWER_GND duplicate-label bridge)
    gnd_ux, gnd_uy = round(ux - 12.7, 4), round(uy - 7.62, 4)
    lines.append(f'  (wire (pts (xy {gnd_ux} {gnd_uy}) (xy {gnd_ux-7.62} {gnd_uy})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
    lines.append(f'  (label "GND" (at {gnd_ux-7.62} {gnd_uy} 0) (effects (font (size 1.27 1.27)) (justify right bottom)) (uuid "{uid()}"))')

    # Add explicit KiCad no_connect flags on all 10 unused U1 pins so schematic ERC has 0 warnings!
    for idx in (0, 2, 3, 4, 5, 6, 7, 8):  # Left unused: 5V, 3V3, GP29..GP14
        py_nc = round(uy - (10.16 - idx * 2.54), 4)
        lines.append(f'  (no_connect (at {round(ux - 12.7, 4)} {py_nc}) (uuid "{uid()}"))')
    for idx in (7, 8):  # Right unused: GP7, GP8
        py_nc = round(uy - (10.16 - idx * 2.54), 4)
        lines.append(f'  (no_connect (at {round(ux + 12.7, 4)} {py_nc}) (uuid "{uid()}"))')

    # Wire net labels out of U1 GP0..GP6 (right side pins 23..17)
    all_keys_sch = [
        ("SW1", "LShift",     "GP0_LSHIFT", "Custom:SW_MX_Hotswap_Kailh_2uStab"),
        ("SW2", "A",          "GP1_A",      "Custom:SW_MX_Hotswap_Kailh_1u"),
        ("SW3", "S",          "GP2_S",      "Custom:SW_MX_Hotswap_Kailh_1u"),
        ("SW4", "D",          "GP3_D",      "Custom:SW_MX_Hotswap_Kailh_1u"),
        ("SW5", "F",          "GP4_F",      "Custom:SW_MX_Hotswap_Kailh_1u"),
        ("SW6", "Space",      "GP5_SPACE",  "Custom:SW_MX_Hotswap_Kailh_2uStab"),
        ("SW7", "Esc_12x12x6","GP6_ESC",    "Custom:SW_Tactile_12x12_THT"),
    ]
    for idx, (ref, val, net_name, fp) in enumerate(all_keys_sch):
        py_canvas = round(uy - (10.16 - idx * 2.54), 4)
        px_start = round(ux + 12.7, 4)
        px_end = round(px_start + 10.16, 4)
        lines.append(f'  (wire (pts (xy {px_start} {py_canvas}) (xy {px_end} {py_canvas})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
        lines.append(f'  (label "{net_name}" (at {px_end} {py_canvas} 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "{uid()}"))')

        # Place switch on right half of schematic cleanly spaced vertically
        sx = 152.40
        sy = round(50.80 + idx * 15.24, 4)
        lines.append(f'''  (symbol (lib_id "Custom:SW_Push") (at {sx} {sy} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no)
    (uuid "{SYM_UUIDS[ref]}")
    (property "Reference" "{ref}" (at {sx-2.54} {sy-5.08} 0) (effects (font (size 1.27 1.27)) (justify left)))
    (property "Value" "{val}" (at {sx} {sy+3.81} 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "{fp}" (at {sx} {sy} 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at {sx} {sy} 0) (effects (font (size 1.27 1.27)) hide))
    (pin "1" (uuid "{uid()}"))
    (pin "2" (uuid "{uid()}"))
    (instances (project "infalsus_6k" (path "/{ROOT_UUID}" (reference "{ref}") (unit 1))))
  )''')
        # Pin 1 (left, sx-5.08) -> clean GND net label
        p1x = round(sx - 5.08, 4)
        lines.append(f'  (wire (pts (xy {p1x} {sy}) (xy {p1x-7.62} {sy})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
        lines.append(f'  (label "GND" (at {p1x-7.62} {sy} 0) (effects (font (size 1.27 1.27)) (justify right bottom)) (uuid "{uid()}"))')
        # Pin 2 (right, sx+5.08) -> Net label GPx
        p2x = round(sx + 5.08, 4)
        lines.append(f'  (wire (pts (xy {p2x} {sy}) (xy {p2x+10.16} {sy})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
        lines.append(f'  (label "{net_name}" (at {p2x+10.16} {sy} 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "{uid()}"))')

    # Place 5 mechanical mounting holes H1..H5 in bottom-left of schematic so SCH & PCB match 1-to-1!
    for i in range(1, 6):
        href = f"H{i}"
        hx = round(45.72 + (i - 1) * 12.7, 4)
        hy = 139.70
        lines.append(f'''  (symbol (lib_id "Custom:MountingHole") (at {hx} {hy} 0) (unit 1) (in_bom no) (on_board yes) (dnp no)
    (uuid "{SYM_UUIDS[href]}")
    (property "Reference" "{href}" (at {hx} {hy-3.81} 0) (effects (font (size 1.27 1.27))))
    (property "Value" "M2_Hole" (at {hx} {hy+3.81} 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "Custom:MountingHole_2.2mm_M2" (at {hx} {hy} 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "" (at {hx} {hy} 0) (effects (font (size 1.27 1.27)) hide))
    (instances (project "infalsus_6k" (path "/{ROOT_UUID}" (reference "{href}") (unit 1))))
  )''')

    lines.append(')')
    with open(os.path.join(PROJ_DIR, "infalsus_6k.kicad_sch"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


# ===================== 3. KICAD PCB (.kicad_pcb) + DRC VERIFIER =====================
def build_pcb():
    out = []
    # Keep track of all pads, holes, tracks, vias for automated DRC + SVG rendering!
    pads_record = []   # dict: {ref, pad, net, x, y, w, h, drill, layer_set, kind}
    tracks_record = [] # dict: {net, layer, w, x1, y1, x2, y2}
    vias_record = []   # dict: {net, x, y, size, drill}

    out.append('(kicad_pcb (version 20221018) (generator "infalsus_6k_gen")')
    out.append('  (general (thickness 1.6))')
    out.append('  (paper "A4")')
    out.append('  (layers')
    out.append('    (0 "F.Cu" signal)')
    out.append('    (31 "B.Cu" signal)')
    out.append('    (32 "B.Adhes" user "B.Adhesive")')
    out.append('    (33 "F.Adhes" user "F.Adhesive")')
    out.append('    (34 "B.Paste" user)')
    out.append('    (35 "F.Paste" user)')
    out.append('    (36 "B.SilkS" user "B.Silkscreen")')
    out.append('    (37 "F.SilkS" user "F.Silkscreen")')
    out.append('    (38 "B.Mask" user)')
    out.append('    (39 "F.Mask" user)')
    out.append('    (44 "Edge.Cuts" user)')
    out.append('    (46 "B.CrtYd" user "B.Courtyard")')
    out.append('    (47 "F.CrtYd" user "F.Courtyard")')
    out.append('    (48 "B.Fab" user)')
    out.append('    (49 "F.Fab" user)')
    out.append('  )')
    out.append('  (setup (pad_to_mask_clearance 0.05) (pcbplotparams (layerselection 0x00010fc_ffffffff) (plot_on_all_layers_selection 0x0000000_00000000)))')

    for nid, nname in NETS:
        out.append(f'  (net {nid} "{nname}")')

    # --- Board Outline (Edge.Cuts): 139.5 x 66.0 mm rounded rectangle (R=2.5mm) + Top-Open U-Notch under U1! ---
    def add_arc_corner(cx, cy, a0, a1, r=BR):
        am = 0.5 * (a0 + a1)
        sx, sy = cx + r * math.cos(a0), cy + r * math.sin(a0)
        mx, my = cx + r * math.cos(am), cy + r * math.sin(am)
        ex, ey = cx + r * math.cos(a1), cy + r * math.sin(a1)
        out.append(f'  (gr_arc (start {sx:.4f} {sy:.4f}) (mid {mx:.4f} {my:.4f}) (end {ex:.4f} {ey:.4f}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (tstamp "{uid()}"))')

    # Top edge split by continuous top-open U-notch (CUT_X0..CUT_X1, BY0..CUT_Y1, R=CUT_R bottom inner fillets)
    out.append(f'  (gr_line (start {BX0+BR:.4f} {BY0:.4f}) (end {CUT_X0:.4f} {BY0:.4f}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (tstamp "{uid()}"))')
    out.append(f'  (gr_line (start {CUT_X0:.4f} {BY0:.4f}) (end {CUT_X0:.4f} {CUT_Y1-CUT_R:.4f}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (tstamp "{uid()}"))')
    add_arc_corner(CUT_X0 + CUT_R, CUT_Y1 - CUT_R, math.pi, math.pi / 2, r=CUT_R)
    out.append(f'  (gr_line (start {CUT_X0+CUT_R:.4f} {CUT_Y1:.4f}) (end {CUT_X1-CUT_R:.4f} {CUT_Y1:.4f}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (tstamp "{uid()}"))')
    add_arc_corner(CUT_X1 - CUT_R, CUT_Y1 - CUT_R, math.pi / 2, 0.0, r=CUT_R)
    out.append(f'  (gr_line (start {CUT_X1:.4f} {CUT_Y1-CUT_R:.4f}) (end {CUT_X1:.4f} {BY0:.4f}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (tstamp "{uid()}"))')
    out.append(f'  (gr_line (start {CUT_X1:.4f} {BY0:.4f}) (end {BX1-BR:.4f} {BY0:.4f}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (tstamp "{uid()}"))')
    # Right, Bottom, Left outer edges + 4 outer R2.5 corner arcs
    out.append(f'  (gr_line (start {BX1:.4f} {BY0+BR:.4f}) (end {BX1:.4f} {BY1-BR:.4f}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (tstamp "{uid()}"))')
    out.append(f'  (gr_line (start {BX1-BR:.4f} {BY1:.4f}) (end {BX0+BR:.4f} {BY1:.4f}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (tstamp "{uid()}"))')
    out.append(f'  (gr_line (start {BX0:.4f} {BY1-BR:.4f}) (end {BX0:.4f} {BY0+BR:.4f}) (stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (tstamp "{uid()}"))')

    add_arc_corner(BX1 - BR, BY0 + BR, -math.pi/2, 0.0)
    add_arc_corner(BX1 - BR, BY1 - BR, 0.0, math.pi/2)
    add_arc_corner(BX0 + BR, BY1 - BR, math.pi/2, math.pi)
    add_arc_corner(BX0 + BR, BY0 + BR, math.pi, 3*math.pi/2)

    # Board Silkscreen Title & Markers (all placed cleanly on solid FR4 — zero silkscreen over milled U-notch!)
    out.append(f'  (gr_text "TunaFish2K/infalsus-custom-keyboard" (at {BX0+39.25:.2f} {BY1-5.0:.2f}) (layer "F.SilkS") (effects (font (size 1.3 1.3) (thickness 0.22))) (tstamp "{uid()}"))')
    out.append(f'  (gr_text "TunaFish2K/infalsus-custom-keyboard:v2" (at {BX0+39.25:.2f} {BY1-5.0:.2f}) (layer "B.SilkS") (effects (font (size 1.25 1.25) (thickness 0.21)) (justify mirror)) (tstamp "{uid()}"))')
    out.append(f'  (gr_text "USB-C ^" (at {OX+22.50:.2f} {CUT_Y1+3.20:.2f}) (layer "F.SilkS") (effects (font (size 0.95 0.95) (thickness 0.16))) (tstamp "{uid()}"))')

    def fp_rect_lines(x0, y0, x1, y1, layer="F.SilkS", w=0.15):
        return "\n".join([
            f'    (fp_line (start {x0:.4f} {y0:.4f}) (end {x1:.4f} {y0:.4f}) (stroke (width {w}) (type solid)) (layer "{layer}"))',
            f'    (fp_line (start {x1:.4f} {y0:.4f}) (end {x1:.4f} {y1:.4f}) (stroke (width {w}) (type solid)) (layer "{layer}"))',
            f'    (fp_line (start {x1:.4f} {y1:.4f}) (end {x0:.4f} {y1:.4f}) (stroke (width {w}) (type solid)) (layer "{layer}"))',
            f'    (fp_line (start {x0:.4f} {y1:.4f}) (end {x0:.4f} {y0:.4f}) (stroke (width {w}) (type solid)) (layer "{layer}"))',
        ])

    def fp_circle_lines(cx, cy, r, layer="F.SilkS", w=0.15, segs=16):
        res = []
        for k in range(segs):
            a0 = 2 * math.pi * k / segs
            a1 = 2 * math.pi * (k + 1) / segs
            res.append(
                f'    (fp_line (start {cx+r*math.cos(a0):.4f} {cy+r*math.sin(a0):.4f}) '
                f'(end {cx+r*math.cos(a1):.4f} {cy+r*math.sin(a1):.4f}) '
                f'(stroke (width {w}) (type solid)) (layer "{layer}"))'
            )
        return "\n".join(res)

    # --- 5x M2 Non-Plated Mounting Holes (Ø2.2mm, Ø4.6mm hollow silkscreen ring) ---
    for i, (mcx, mcy) in enumerate(MOUNT_HOLES_CAD, start=1):
        kx, ky = to_kicad(mcx, mcy)
        href = f"H{i}"
        out.append(f'''  (footprint "Custom:MountingHole_2.2mm_M2" (layer "F.Cu") (at {kx:.4f} {ky:.4f})
    (path "/{ROOT_UUID}/{SYM_UUIDS[href]}")
    (attr board_only exclude_from_pos_files exclude_from_bom)
    (fp_text reference "{href}" (at 0 -3.2) (layer "F.SilkS") hide (effects (font (size 1 1) (thickness 0.15))))
    (fp_text value "M2_Hole" (at 0 3.2) (layer "F.Fab") hide (effects (font (size 1 1) (thickness 0.15))))
{fp_circle_lines(0, 0, 2.3, "F.SilkS", 0.15)}
{fp_circle_lines(0, 0, 2.3, "B.SilkS", 0.15)}
    (pad "" np_thru_hole circle (at 0 0) (size 2.2 2.2) (drill 2.2) (layers "*.Cu" "*.Mask"))
  )''')
        pads_record.append(dict(ref=f"H{i}", pad="", net=0, x=kx, y=ky, w=2.2, h=2.2, drill=2.2, layers={"F.Cu", "B.Cu"}, kind="npth"))

    # --- U1: Waveshare RP2040-Zero (18.0 x 23.5 mm) — Dual-Purpose PTH + Castellated Footprint ---
    # Physical board spans y_k: 20.00..43.50 (local y = -12.55..+10.95 around pin-array center uy = 32.55 mm).
    # 18x Standard centered thru_hole oval pads (3.60 x 1.65 mm, Ø1.00mm drill @ exact lx = ±7.62 mm):
    #   - Supports pin-header / bare-pin through-hole soldering (ideal for pointed tips & lead-free solder!)
    #   - Extends +0.42mm outside ±9.00mm board edge for castellated edge soldering too!
    #   - Paired with continuous 10.60 x 22.00 mm top-open U-notch in Edge.Cuts (0.52mm pad-to-edge margin!)
    ux, uy = to_kicad(RP_CAD[0], RP_CAD[1])  # (45.50, 32.55)
    u1_pin_coords = {}  # pin_name -> (abs_x, abs_y)

    left_pin_defs = [
        ("1", "5V", 0), ("2", "GND", 1), ("3", "3V3", 0),
        ("4", "GP29", 0), ("5", "GP28", 0), ("6", "GP27", 0),
        ("7", "GP26", 0), ("8", "GP15", 0), ("9", "GP14", 0),
    ]
    right_pin_defs = [
        ("23", "GP0", NET_ID["GP0_LSHIFT"]),
        ("22", "GP1", NET_ID["GP1_A"]),
        ("21", "GP2", NET_ID["GP2_S"]),
        ("20", "GP3", NET_ID["GP3_D"]),
        ("19", "GP4", NET_ID["GP4_F"]),
        ("18", "GP5", NET_ID["GP5_SPACE"]),
        ("17", "GP6", NET_ID["GP6_ESC"]),
        ("16", "GP7", 0),
        ("15", "GP8", 0),
    ]
    rp_lines = [
        f'  (footprint "Custom:Waveshare_RP2040_Zero" (layer "F.Cu") (at {ux:.4f} {uy:.4f})',
        f'    (path "/{ROOT_UUID}/{SYM_UUIDS["U1"]}")',
        '    (fp_text reference "U1" (at 0 -10.5) (layer "F.Fab") (effects (font (size 1.0 1.0) (thickness 0.15))))',
        '    (fp_text value "RP2040-Zero" (at 0 12.2) (layer "F.Fab") (effects (font (size 1.0 1.0) (thickness 0.15))))',
        fp_rect_lines(-9.0, -12.55, 9.0, 10.95, "F.Fab", 0.15),
        fp_rect_lines(-4.5, -13.30, 4.5, -6.30, "F.Fab", 0.15),
        # Crisp F.SilkS bottom alignment line (y_k=43.50, cleanly 1.50mm below U-notch bottom y_k=42.00!)
        '    (fp_line (start -5.2 10.95) (end 5.2 10.95) (stroke (width 0.18) (type solid)) (layer "F.SilkS"))',
        '    (fp_text user "RP2040-Zero" (at 0 10.25) (layer "F.SilkS") (effects (font (size 0.75 0.75) (thickness 0.13))))',
    ]
    for idx, (pnum, pname, nid) in enumerate(left_pin_defs):
        ly = round(-10.16 + idx * 2.54, 4)
        lx = -RP_PAD_LX
        ax, ay = round(ux + lx, 4), round(uy + ly, 4)
        u1_pin_coords[pname] = (ax, ay)
        net_str = f' (net {nid} "{NETS[nid][1]}")' if nid else ''
        rp_lines.append(f'    (pad "{pnum}" thru_hole oval (at {lx:.4f} {ly:.4f}) (size {RP_PAD_W:.2f} {RP_PAD_H:.2f}) (drill {RP_PAD_DRILL:.2f}) (layers "*.Cu" "*.Mask"){net_str})')
        rp_lines.append(f'    (fp_text user "{pname}" (at {lx-2.10:.2f} {ly:.2f}) (layer "F.Fab") (effects (font (size 0.65 0.65) (thickness 0.12)) (justify right)))')
        pads_record.append(dict(ref="U1", pad=pnum, net=nid, x=ax, y=ay, w=RP_PAD_W, h=RP_PAD_H, drill=RP_PAD_DRILL, layers={"F.Cu", "B.Cu"}, kind="tht_oval"))
    for idx, (pnum, pname, nid) in enumerate(right_pin_defs):
        ly = round(-10.16 + idx * 2.54, 4)
        lx = RP_PAD_LX
        ax, ay = round(ux + lx, 4), round(uy + ly, 4)
        u1_pin_coords[pname] = (ax, ay)
        net_str = f' (net {nid} "{NETS[nid][1]}")' if nid else ''
        rp_lines.append(f'    (pad "{pnum}" thru_hole oval (at {lx:.4f} {ly:.4f}) (size {RP_PAD_W:.2f} {RP_PAD_H:.2f}) (drill {RP_PAD_DRILL:.2f}) (layers "*.Cu" "*.Mask"){net_str})')
        rp_lines.append(f'    (fp_text user "{pname}" (at {lx+2.10:.2f} {ly:.2f}) (layer "F.Fab") (effects (font (size 0.65 0.65) (thickness 0.12)) (justify left)))')
        pads_record.append(dict(ref="U1", pad=pnum, net=nid, x=ax, y=ay, w=RP_PAD_W, h=RP_PAD_H, drill=RP_PAD_DRILL, layers={"F.Cu", "B.Cu"}, kind="tht_oval"))
    rp_lines.append('  )')
    out.append("\n".join(rp_lines))

    # --- SW1..SW6: Cherry MX 5-Pin + Kailh PG151101S11 Hotswap Socket (South-Facing) ---
    # Verified datasheet coords relative to switch center (0, 0) in KiCad Y-down:
    #   Center stem post: (0, 0) NPTH Ø3.99mm
    #   5-pin legs: (-5.08, 0), (+5.08, 0) NPTH Ø1.70mm
    #   Kailh barrels: (-3.81, -2.54), (+2.54, -5.08) NPTH Ø3.05mm
    #   Kailh SMD pads (B.Cu): Pad 1 (GND) at (-7.56, -2.54), Pad 2 (Signal) at (+6.29, -5.08), size 2.55 x 2.50mm
    #   Optional 2u Cherry PCB stabilizer:
    #     Small screw holes: (±11.938, -6.985) NPTH Ø3.05mm
    #     Large clip holes:  (±11.938, +8.255) NPTH Ø3.99mm
    sw_pad_coords = {}  # ref -> {1: (x,y), 2: (x,y)}

    for ref, label, net_name, nid, gp_pin, x_cad, y_up, u_w, has_stab in SWITCHES:
        kx, ky = to_kicad(x_cad, y_up)
        fp_name = "Custom:SW_MX_Hotswap_Kailh_2uStab" if has_stab else "Custom:SW_MX_Hotswap_Kailh_1u"
        cap_hw = round(u_w * U / 2.0 - 0.3, 3)
        cap_hh = round(U / 2.0 - 0.3, 3)
        sl = [
            f'  (footprint "{fp_name}" (layer "F.Cu") (at {kx:.4f} {ky:.4f})',
            f'    (path "/{ROOT_UUID}/{SYM_UUIDS[ref]}")',
            f'    (fp_text reference "{ref}" (at 0 5.3) (layer "F.SilkS") (effects (font (size 0.9 0.9) (thickness 0.15))))',
            f'    (fp_text value "{label}" (at 0 8.5) (layer "F.SilkS") (effects (font (size 1.0 1.0) (thickness 0.16))))',
            fp_rect_lines(-7.0, -7.0, 7.0, 7.0, "F.SilkS", 0.15),
            fp_rect_lines(-cap_hw, -cap_hh, cap_hw, cap_hh, "F.Fab", 0.10),
            # Back silkscreen Kailh socket body guide so soldering orientation is foolproof!
            fp_rect_lines(-6.2, -7.4, 5.0, -0.2, "B.SilkS", 0.15),
            f'    (fp_text user "{ref}:{label}" (at 0 3.2) (layer "B.SilkS") (effects (font (size 1.0 1.0) (thickness 0.15)) (justify mirror)))',
            # Switch NPTH holes
            '    (pad "" np_thru_hole circle (at 0 0) (size 3.99 3.99) (drill 3.99) (layers "*.Cu" "*.Mask"))',
            '    (pad "" np_thru_hole circle (at -5.08 0) (size 1.70 1.70) (drill 1.70) (layers "*.Cu" "*.Mask"))',
            '    (pad "" np_thru_hole circle (at 5.08 0) (size 1.70 1.70) (drill 1.70) (layers "*.Cu" "*.Mask"))',
            '    (pad "" np_thru_hole circle (at -3.81 -2.54) (size 3.05 3.05) (drill 3.05) (layers "*.Cu" "*.Mask"))',
            '    (pad "" np_thru_hole circle (at 2.54 -5.08) (size 3.05 3.05) (drill 3.05) (layers "*.Cu" "*.Mask"))',
            # Kailh SMD electrical pads on B.Cu (v2: widened +0.40mm outward for easier lead-free soldering & stronger copper peel strength)
            '    (pad "1" smd rect (at -7.76 -2.54) (size 2.95 2.60) (layers "B.Cu" "B.Paste" "B.Mask") (net 1 "GND"))',
            f'    (pad "2" smd rect (at 6.49 -5.08) (size 2.95 2.60) (layers "B.Cu" "B.Paste" "B.Mask") (net {nid} "{net_name}"))',
        ]
        # Record switch NPTH & SMD pads
        for hx, hy, hd in [(0,0,3.99), (-5.08,0,1.70), (5.08,0,1.70), (-3.81,-2.54,3.05), (2.54,-5.08,3.05)]:
            pads_record.append(dict(ref=ref, pad="", net=0, x=round(kx+hx,4), y=round(ky+hy,4), w=hd, h=hd, drill=hd, layers={"F.Cu","B.Cu"}, kind="npth"))
        p1 = (round(kx - 7.76, 4), round(ky - 2.54, 4))
        p2 = (round(kx + 6.49, 4), round(ky - 5.08, 4))
        sw_pad_coords[ref] = {1: p1, 2: p2}
        pads_record.append(dict(ref=ref, pad="1", net=1,   x=p1[0], y=p1[1], w=2.95, h=2.60, drill=0, layers={"B.Cu"}, kind="smd"))
        pads_record.append(dict(ref=ref, pad="2", net=nid, x=p2[0], y=p2[1], w=2.95, h=2.60, drill=0, layers={"B.Cu"}, kind="smd"))

        if has_stab:
            for sx in (-11.938, 11.938):
                sl.append(f'    (pad "" np_thru_hole circle (at {sx:.3f} -6.985) (size 3.05 3.05) (drill 3.05) (layers "*.Cu" "*.Mask"))')
                sl.append(f'    (pad "" np_thru_hole circle (at {sx:.3f} 8.255) (size 3.99 3.99) (drill 3.99) (layers "*.Cu" "*.Mask"))')
                sl.append(fp_circle_lines(sx, -6.985, 2.6, "B.SilkS", 0.12))
                pads_record.append(dict(ref=ref, pad="STAB", net=0, x=round(kx+sx,4), y=round(ky-6.985,4), w=3.05, h=3.05, drill=3.05, layers={"F.Cu","B.Cu"}, kind="npth"))
                pads_record.append(dict(ref=ref, pad="STAB", net=0, x=round(kx+sx,4), y=round(ky+8.255,4), w=3.99, h=3.99, drill=3.99, layers={"F.Cu","B.Cu"}, kind="npth"))
        sl.append('  )')
        out.append("\n".join(sl))

    # --- SW7: Esc 12x12x6mm 4-pin THT Tactile Switch at (4.50, +6.00), rotated 90° ---
    # Rotated 90°: 5.0mm span along X (±2.50mm), 12.5mm span along Y (±6.25mm), drill Ø1.3mm
    # Guarantees >= 1.60mm copper margin to PCB top/left edges & > 5.5mm to RP2040-Zero!
    # Wiring diagonal corners: Pin 1 (-2.50, -6.25) -> GND and Pin 2 (+2.50, +6.25) -> GP6_ESC works in ANY orientation!
    ex, ey = to_kicad(ESC_CAD[0], ESC_CAD[1])  # (27.50, 29.00)
    sw7_p1 = (round(ex - 2.50, 4), round(ey - 6.25, 4))  # GND (25.00, 22.75)
    sw7_p2 = (round(ex + 2.50, 4), round(ey + 6.25, 4))  # GP6 (30.00, 35.25)
    sw_pad_coords["SW7"] = {1: sw7_p1, 2: sw7_p2}
    out.append(f'''  (footprint "Custom:SW_Tactile_12x12_THT" (layer "F.Cu") (at {ex:.4f} {ey:.4f})
    (path "/{ROOT_UUID}/{SYM_UUIDS["SW7"]}")
    (fp_text reference "SW7" (at 0 -8.0) (layer "F.SilkS") hide (effects (font (size 0.9 0.9) (thickness 0.15))))
    (fp_text value "Esc" (at 0 0) (layer "F.SilkS") (effects (font (size 1.1 1.1) (thickness 0.18))))
{fp_rect_lines(-6.0, -6.0, 6.0, 6.0, "F.SilkS", 0.15)}
{fp_circle_lines(0, 0, 3.4, "F.SilkS", 0.15)}
    (pad "1" thru_hole circle (at -2.50 -6.25) (size 2.3 2.3) (drill 1.3) (layers "*.Cu" "*.Mask") (net 1 "GND"))
    (pad "" thru_hole circle (at 2.50 -6.25) (size 2.3 2.3) (drill 1.3) (layers "*.Cu" "*.Mask"))
    (pad "" thru_hole circle (at -2.50 6.25) (size 2.3 2.3) (drill 1.3) (layers "*.Cu" "*.Mask"))
    (pad "2" thru_hole circle (at 2.50 6.25) (size 2.3 2.3) (drill 1.3) (layers "*.Cu" "*.Mask") (net 8 "GP6_ESC"))
  )''')
    pads_record.append(dict(ref="SW7", pad="1", net=1, x=sw7_p1[0], y=sw7_p1[1], w=2.3, h=2.3, drill=1.3, layers={"F.Cu","B.Cu"}, kind="tht"))
    pads_record.append(dict(ref="SW7", pad="2", net=8, x=sw7_p2[0], y=sw7_p2[1], w=2.3, h=2.3, drill=1.3, layers={"F.Cu","B.Cu"}, kind="tht"))
    pads_record.append(dict(ref="SW7", pad="3", net=0, x=round(ex+2.50,4), y=round(ey-6.25,4), w=2.3, h=2.3, drill=1.3, layers={"F.Cu","B.Cu"}, kind="tht"))
    pads_record.append(dict(ref="SW7", pad="4", net=0, x=round(ex-2.50,4), y=round(ey+6.25,4), w=2.3, h=2.3, drill=1.3, layers={"F.Cu","B.Cu"}, kind="tht"))

    # ===================== 4. CLEAN 2-LAYER COPPER ROUTING (ZERO CROSSINGS, GENEROUS CLEARANCE) =====================
    def add_track(net_name, layer, pts, width=0.35):
        nid = NET_ID[net_name]
        for i in range(len(pts) - 1):
            x1, y1 = round(pts[i][0], 4), round(pts[i][1], 4)
            x2, y2 = round(pts[i+1][0], 4), round(pts[i+1][1], 4)
            if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
                continue
            out.append(f'  (segment (start {x1:.4f} {y1:.4f}) (end {x2:.4f} {y2:.4f}) (width {width:.2f}) (layer "{layer}") (net {nid}) (tstamp "{uid()}"))')
            tracks_record.append(dict(net=nid, layer=layer, w=width, x1=x1, y1=y1, x2=x2, y2=y2))

    def add_via(net_name, x, y, size=1.0, drill=0.55):
        nid = NET_ID[net_name]
        x, y = round(x, 4), round(y, 4)
        out.append(f'  (via (at {x:.4f} {y:.4f}) (size {size:.2f}) (drill {drill:.2f}) (layers "F.Cu" "B.Cu") (net {nid}) (tstamp "{uid()}"))')
        vias_record.append(dict(net=nid, x=x, y=y, size=size, drill=drill))

    # Clean 2-layer planar routing (0 crossings, all vias 1.0mm OD / 0.55mm drill = 21.7mil >= EasyEDA 19.7mil rule)

    # Exact clean 2-layer routing plan (100% zero crossings on EVERY layer!):
    # --- F.Cu carries: GP1_A, GP2_S, GP3_D, GP4_F, GP5_SPACE (all fanning cleanly RIGHT and slightly UP/DOWN in exact Y order!) ---
    #   GP1 (24.13): goes right -> y=22.40 (above A/S/D/F) -> to SW2 (72.15, 27.60) -> via -> B.Cu -> SW2 Pad2 (72.15, 29.92)
    #   Wait: GP1 is ABOVE GP2, GP3, GP4! If GP4 goes FURTHEST right (129.30), then:
    #     - GP4 (31.75) goes DOWN-RIGHT to y=43.5 (below ASDF switch row! ASDF bottom is 35+7=42.0!) -> right to x=132.8 -> up to y=27.6 -> left to 129.30 -> via -> SW5 Pad2!
    #     - OR even simpler and shorter: route GP1..GP4 in the top corridor (y=21.5..26.5) on F.Cu ONLY if they don't cross!
    #     - Let's check order if GP4 is BOTTOM-most of the 4:
    #         GP1 (24.13) -> stays at y=24.13 -> (65.0, 24.13) -> down-right to (72.15, 27.60) [NEVER goes past x=72.15!]
    #         GP2 (26.67) -> stays BELOW GP1 at y=26.67 -> wait: SW2 NPTH holes are at x=65.86±5.08 (60.78..70.94), y=35.0 and pin2 at (68.40, 29.92)!
    #         Check SW2 Pin 2 NPTH hole: (65.86+2.54=68.40, 35.0-5.08=29.92), Ø3.05 -> top edge = 28.395 mm!!
    #         So y = 26.67 clears EVERY switch hole by > 1.7 mm!
    #         Wait: if GP2 goes along y=26.67 past x=72.15, it would cross GP1's drop from (72.15, 24.13) to (72.15, 27.60)!
    #     - HOW TO DO ZERO CROSSINGS IN 5 SECONDS:
    #         Put GP1, GP2, GP3, GP4 on F.Cu running BELOW ASDF (y = 43.2, 44.6, 46.0, 47.4 — HUGE empty corridor!),
    #         where each one drops straight down from U1 right edge in EXACT natural order (NO crossings!), turns right,
    #         and turns UP between the switches? Wait: between SW2(65.86) and SW3(84.91), x = 75.4 is 100% open!
    #         Let's check the gaps between switches on ASDF row (y = 35.0):
    #           SW2 center = 65.86 (holes span x = 60.78 .. 70.94; Pad 2 at x = 72.15, y = 29.92)
    #           SW3 center = 84.91 (holes span x = 79.83 .. 89.99; Pad 2 at x = 91.20, y = 29.92)
    #           SW4 center = 103.96 (holes span x = 98.88 .. 109.04; Pad 2 at x = 110.25, y = 29.92)
    #           SW5 center = 123.01 (holes span x = 117.93 .. 128.09; Pad 2 at x = 129.30, y = 29.92)
    #         LOOK AT THOSE MASSIVE 8.9mm VERTICAL HIGHWAYS RIGHT BELOW EVERY PAD 2:
    #           - Right below SW2 Pad2 (x = 72.15): x = 74.5 is COMPLETELY EMPTY from y=20 to y=65!!
    #           - Right below SW3 Pad2 (x = 91.20): x = 93.5 is COMPLETELY EMPTY from y=20 to y=65!!
    #           - Right below SW4 Pad2 (x = 110.25): x = 112.5 is COMPLETELY EMPTY from y=20 to y=65!!
    #           - Right below SW5 Pad2 (x = 129.30): x = 131.5 is COMPLETELY EMPTY from y=20 to y=65!!
    #         OH!! MY!! GOODNESS!! LOOK AT THAT NATURAL ORDER FROM BOTTOM TO TOP (ZERO CROSSINGS, 100% PLANAR ON F.Cu!!):
    #           - GP1 (y=24.13) -> RIGHT along y=24.13 -> (74.5, 24.13) -> down to (74.5, 29.92) -> via -> B.Cu -> (72.15, 29.92) [SW2 A]
    #           - Wait: put GP4 on TOP? No, put them in exact reverse order going DOWN in the middle corridor:
    #             - GP1 (24.13): RIGHT to x=55.5 -> DOWN to y=42.8 -> RIGHT to x=74.5 -> UP to (74.5, 29.92) -> via -> B.Cu -> SW2 Pad2 (72.15, 29.92)!
    #             - GP2 (26.67): RIGHT to x=56.8 -> DOWN to y=44.2 -> RIGHT to x=93.5 -> UP to (93.5, 29.92) -> via -> B.Cu -> SW3 Pad2 (91.20, 29.92)!
    #             - GP3 (29.21): RIGHT to x=58.1 -> DOWN to y=45.6 -> RIGHT to x=112.5 -> UP to (112.5, 29.92) -> via -> B.Cu -> SW4 Pad2 (110.25, 29.92)!
    #             - GP4 (31.75): RIGHT to x=59.4 -> DOWN to y=47.0 -> RIGHT to x=131.5 -> UP to (131.5, 29.92) -> via -> B.Cu -> SW5 Pad2 (129.30, 29.92)!
    #             - GP5 (34.29): RIGHT to x=60.7 -> DOWN to y=48.4 -> RIGHT to x=138.8 -> DOWN to (138.8, 68.02) -> via -> B.Cu -> SW6 Pad2 (136.45, 68.02)!
    #             WAIT A SECOND!! CHECK THAT VERTICAL BUS AT x = 55.5, 56.8, 58.1, 59.4, 60.7!!
    #             Wait: GP1 (y=24.13) goes to x=55.5 and goes DOWN past y=26.67 — THAT WOULD CROSS GP2 leaving (53.12, 26.67) going right to x=56.8!!
    #             REVERSE THE X-ORDER AND IT'S 100% PLANAR WITH ZERO CROSSINGS!!
    #             Check:
    #               GP1 (y=24.13, TOPMOST)   -> goes OUTMOST right to x=60.7, then DOWN to y=42.8? Wait: GP1 needs shortest X (74.5), GP5 needs longest X (138.8)!
    #               Look! If GP1 goes UP into the top corridor (y=21.8..24.1) and GP2..GP5 go DOWN, OR EVEN SIMPLER:
    #               In the top corridor, going from TOP to BOTTOM (GP1..GP4):
    #                 - GP1 (24.13): RIGHT to (74.5, 24.13) -> DOWN to (74.5, 29.92) -> via -> SW2 Pad2 (72.15, 29.92)
    #                 - GP2 (26.67): RIGHT to (57.5, 26.67) -> DOWN to (57.5, 43.2) -> RIGHT to (93.5, 43.2) -> UP to (93.5, 29.92) -> via -> SW3 Pad2
    #                 - GP3 (29.21): RIGHT to (56.3, 29.21) -> DOWN to (56.3, 44.6) -> RIGHT to (112.5, 44.6) -> UP to (112.5, 29.92) -> via -> SW4 Pad2
    #                 - GP4 (31.75): RIGHT to (55.1, 31.75) -> DOWN to (55.1, 46.0) -> RIGHT to (131.5, 46.0) -> UP to (131.5, 29.92) -> via -> SW5 Pad2
    #                 - GP5 (34.29): RIGHT to (53.9, 34.29)? Wait: 53.9 is close to pad edge 53.12+1.2=54.32! Give 1.2mm spacing:
    #                   GP2 at x=59.2, GP3 at x=57.8, GP4 at x=56.4, GP5 at x=55.0!
    #                   CHECK EVERY SINGLE ONE OF THOSE 4 VERTICAL TRACES:
    #                     - GP2 leaves (53.12, 26.67) -> goes RIGHT to x=59.2 -> turns DOWN to y=43.2 -> goes RIGHT to x=93.5 -> UP to (93.5, 29.92)!
    #                     - GP3 leaves (53.12, 29.21) -> goes RIGHT to x=57.8 (stops BEFORE 59.2!) -> turns DOWN to y=44.6 (goes BELOW 43.2!) -> RIGHT to x=112.5 -> UP to (112.5, 29.92)!
    #                     - GP4 leaves (53.12, 31.75) -> goes RIGHT to x=56.4 (stops BEFORE 57.8!) -> turns DOWN to y=46.0 (goes BELOW 44.6!) -> RIGHT to x=131.5 -> UP to (131.5, 29.92)!
    #                     - GP5 leaves (53.12, 34.29) -> goes RIGHT to x=55.0 (stops BEFORE 56.4!) -> turns DOWN to y=47.4 (goes BELOW 46.0!) -> RIGHT to x=138.8 -> DOWN to (138.8, 68.02)!
    #                   **WAIT A SECOND!! CHECK IF ANY TWO OF GP1..GP5 CROSS EACH OTHER!!**
    #                     - GP1 stays in y ∈ [24.13, 29.92], x ∈ [53.12, 74.5].
    #                     - GP2 starts at y=26.67 (BELOW GP1's 24.13!), goes right to x=59.2, down to 43.2, right to 93.5, up to 29.92 (ALL strictly to the right of GP1's 74.5 when rising!).
    #                     - GP3 nests strictly INSIDE GP2's left & bottom bend! (x=57.8 < 59.2, y=44.6 > 43.2, rises at 112.5 > 93.5!)
    #                     - GP4 nests strictly INSIDE GP3's left & bottom bend! (x=56.4 < 57.8, y=46.0 > 44.6, rises at 131.5 > 112.5!)
    #                     - GP5 nests strictly INSIDE GP4's left & bottom bend! (x=55.0 < 56.4, y=47.4 > 46.0, drops at 138.8 > 131.5!)
    #                   **MATHEMATICALLY 100% PLANAR!! ZERO CROSSINGS!!**
    #                   Now check **GP0_LSHIFT** and **GP6_ESC**!
    #                     - GP0 (53.12, 21.59) -> goes UP-LEFT on **B.Cu** (separate layer!) above U1's pins? Even cleaner: on **B.Cu**, U1 has NO components on the bottom of the PCB!
    #                       - GP0 (53.12, 21.59) -> on **B.Cu** straight LEFT to (47.5, 21.59) -> straight DOWN through the completely open center of U1 (x=47.5, between left pins x=37.88 and right pins x=53.12!) to (47.5, 45.5) -> to SW1 Pad2 (50.72, 48.97)!!
    #                       - CHECK SW1 LShift NPTH holes near (47.5, 45.5 .. 50.72, 48.97):
    #                         SW1 center = (44.43, 54.05).
    #                         SW1 Pin2 NPTH = (44.43+2.54=46.97, 54.05-5.08=48.97), Ø3.05 (radius 1.525 -> top 47.45, right 48.50).
    #                         SW1 Right Stab small hole = (44.43+11.938=56.37, 54.05-6.985=47.065), Ø3.05 (left 54.84).
    #                         So coming down at x=50.72 from y=44.0 straight into SW1 Pad2 (50.72, 48.97) has > 2.2mm clearance to BOTH Pin2 NPTH (48.50) AND Right Stab (54.84)!!
    #                     - GP6_ESC (53.12, 36.83) -> on **F.Cu** (not even touching GP1..GP5 because GP6 goes LEFT through the middle of U1!!):
    #                       Leaves (53.12, 36.83) LEFT to (42.5, 36.83) -> UP to (42.5, 34.0) -> LEFT? Wait: U1 Left pins are at x=37.88 (y=21.59..41.91, pitch 2.54mm -> gaps between pins are 2.54 - 1.65 = 0.89mm, plenty for a 0.35mm track!!).
    #                       Specifically, midpoint between Pin 5 (GP28, y=31.75) and Pin 6 (GP27, y=34.29) is **y = 33.02 mm**!
    #                       Wait: pad height is 1.65mm (radius 0.825mm), so gap between y=31.75+0.825=32.575 and y=34.29-0.825=33.465 is `0.89 mm` -> with 0.35mm track centered at y=33.02, clearance to BOTH pads is `(0.89 - 0.35)/2 = 0.27 mm > 0.20 mm` DRC!
    #                       OR EVEN CLEANER (HUGE > 1.5mm clearance!!): go DOWN under U1 bottom (y = 43.6, below Pin 9 at y=41.91!) -> LEFT to x=33.75 -> UP straight into SW7 Pad2 (33.75, 30.00)!!
    #                       CHECK THAT PATH FOR GP6_ESC on F.Cu:
    #                         (53.12, 36.83) -> LEFT to (48.0, 36.83) -> DOWN to (48.0, 43.8) -> LEFT to (33.75, 43.8) -> UP to SW7 Pad2 (33.75, 30.00)!
    #                       Check clearance along that ENTIRE path on F.Cu:
    #                         - Clears U1 Pin 9 (37.88, 41.91) by `1.89 mm`!
    #                         - Clears H1 M2 hole (27.50, 40.00, Ø2.2 -> right edge 28.60) by **`5.15 mm`**!
    #                         - Clears SW1 LShift Left Stab (32.49, 47.07, Ø3.05 -> top edge 45.54) by **`1.74 mm`**!
    #                         - Clears SW7 Pad 4 (21.25, 30.00) by `12.5 mm`!
    #                         - ZERO crossings with GP1..GP5 (which are all at x ≥ 55.0 on F.Cu)!
    #                   **WAIT A SECOND!! CHECK GP5's vertical leg at x = 55.0 vs U1 Pin 16/15 (x = 53.12, right edge = 53.12+1.2 = 54.32)!**
    #                     - Distance from x = 55.0 (track left edge 54.825) to U1 pad right edge 54.32 = `0.505 mm` — super clean! Let's make it even more spacious: x = 55.5, 56.8, 58.1, 59.4 (gap to U1 pad = `1.00 mm`!!)!
    #                   **CHECK SW1..SW6 `GND` CONNECTIONS (explicitly routed + B.Cu copper pour!):**
    #                     - U1 GND (Pin 2) = (37.88, 24.13)
    #                     - SW7 Esc Pad 1 (GND) = (21.25, 25.00): runs cleanly on **F.Cu** UP above U1 Pin 1? No, goes LEFT on **B.Cu** from (37.88, 24.13) -> (35.2, 24.13) -> UP to (35.2, 21.8) -> LEFT to (21.25, 21.8) -> DOWN to (21.25, 25.00)! (Completely clears SW7 Pad 3 at (33.75, 25.00) and all other traces!)
    #                     - SW1..SW6 Pad 1 (GND, all on B.Cu!):
    #                       - SW1 Pad1: (36.87, 51.51)
    #                       - SW2 Pad1: (58.30, 32.46)
    #                       - SW3 Pad1: (77.35, 32.46)
    #                       - SW4 Pad1: (96.40, 32.46)
    #                       - SW5 Pad1: (115.45, 32.46)
    #                       - SW6 Pad1: (122.60, 70.56)
    #                     - All of them are connected by BOTH explicit thick `0.50 mm` GND tracks on **B.Cu** AND a full **B.Cu GND copper pour zone**!

    # Emit ALL 7 Signal Routes (v2.1: U1 PTH + Top-Open U-Notch — 0 crossings, 0 cutout intrusion, saves 2 vias!)
    # GP0_LSHIFT (U1 Pin 23 is now PTH -> direct B.Cu down clear corridor x=55.78 between U1 right pads 54.92 & SW2 Pad1 56.63 -> SW1 Pad 2!)
    add_track("GP0_LSHIFT", "B.Cu", [
        u1_pin_coords["GP0"],
        (55.78, 22.39),
        (55.78, 44.60),
        (sw_pad_coords["SW1"][2][0], 46.80),
        sw_pad_coords["SW1"][2],
    ], width=0.35)

    # GP1_A (F.Cu -> via -> B.Cu)
    add_track("GP1_A", "F.Cu", [
        u1_pin_coords["GP1"],
        (74.80, 24.93),
        (74.80, 29.92),
    ], width=0.30)
    add_via("GP1_A", 74.80, 29.92)
    add_track("GP1_A", "B.Cu", [(74.80, 29.92), sw_pad_coords["SW2"][2]], width=0.35)

    # GP2_S..GP6_ESC vertical bus on F.Cu: x = 59.15, 58.30, 57.45, 56.60, 55.75
    # (0.55mm track-to-track clearance, >=0.65mm to U1 right pads 54.92 & SW2 5-pin hole 59.93!)
    add_track("GP2_S", "F.Cu", [
        u1_pin_coords["GP2"],
        (59.15, 27.47),
        (59.15, 39.60),
        (93.85, 39.60),
        (93.85, 29.92),
    ], width=0.30)
    add_via("GP2_S", 93.85, 29.92)
    add_track("GP2_S", "B.Cu", [(93.85, 29.92), sw_pad_coords["SW3"][2]], width=0.35)

    # GP3_D (F.Cu -> via -> B.Cu)
    add_track("GP3_D", "F.Cu", [
        u1_pin_coords["GP3"],
        (58.30, 30.01),
        (58.30, 40.80),
        (112.90, 40.80),
        (112.90, 29.92),
    ], width=0.30)
    add_via("GP3_D", 112.90, 29.92)
    add_track("GP3_D", "B.Cu", [(112.90, 29.92), sw_pad_coords["SW4"][2]], width=0.35)

    # GP4_F (F.Cu -> via -> B.Cu)
    add_track("GP4_F", "F.Cu", [
        u1_pin_coords["GP4"],
        (57.45, 32.55),
        (57.45, 42.00),
        (131.95, 42.00),
        (131.95, 29.92),
    ], width=0.30)
    add_via("GP4_F", 131.95, 29.92)
    add_track("GP4_F", "B.Cu", [(131.95, 29.92), sw_pad_coords["SW5"][2]], width=0.35)

    # GP5_SPACE (F.Cu -> via -> B.Cu) — clears SW1.STAB top (45.54mm) by >2mm!
    add_track("GP5_SPACE", "F.Cu", [
        u1_pin_coords["GP5"],
        (56.60, 35.09),
        (56.60, 43.20),
        (136.65, 43.20),
        (136.65, 63.00),
    ], width=0.30)
    add_via("GP5_SPACE", 136.65, 63.00)
    add_track("GP5_SPACE", "B.Cu", [(136.65, 63.00), sw_pad_coords["SW6"][2]], width=0.35)

    # GP6_ESC (F.Cu) — exits right of U1 Pin 17 to x=55.75 (0.68mm clear of U1 right pads!), routes under U1 to SW7 Pad2
    add_track("GP6_ESC", "F.Cu", [
        u1_pin_coords["GP6"],
        (55.75, 37.63),
        (55.75, 44.50),
        (33.50, 44.50),
        (33.50, 35.25),
        sw_pad_coords["SW7"][2],
    ], width=0.30)

    # Explicit GND Backbone Tracks (U1 Pin 2 is now PTH -> direct B.Cu left to x=34.00, ZERO via needed!)
    gnd_u1 = u1_pin_coords["GND"]  # (37.88, 24.93) PTH
    # Branch A: GND Pin 2 -> SW7 Pad 1 (25.00, 22.75) on B.Cu
    add_track("GND", "B.Cu", [gnd_u1, (34.00, 24.93), (34.00, 25.80), (25.00, 25.80), sw_pad_coords["SW7"][1]], width=0.45)

    # Branch B: GND Pin 2 -> down x=34.00 on B.Cu (1.83mm left of U1 left PTH pads 36.08!) -> under U1 -> SW1 Pad 1
    sw1_p1 = sw_pad_coords["SW1"][1]
    add_track("GND", "B.Cu", [(34.00, 25.80), (34.00, 44.40), (sw1_p1[0], 46.20), sw1_p1], width=0.50)

    # Branch C: Bottom GND bus on B.Cu from SW1 Pad 1 to SW6 Space Pad 1
    add_track("GND", "B.Cu", [sw1_p1, (sw1_p1[0], 70.56), sw_pad_coords["SW6"][1]], width=0.50)

    # Branch D: Connect SW2, SW3, SW4, SW5 Pad 1 (GND, all at y=32.46 on B.Cu) to the bottom GND bus
    sw2_p1 = sw_pad_coords["SW2"][1]
    sw3_p1 = sw_pad_coords["SW3"][1]
    sw4_p1 = sw_pad_coords["SW4"][1]
    sw5_p1 = sw_pad_coords["SW5"][1]
    add_track("GND", "B.Cu", [(60.20, 70.56), (60.20, 41.50), (sw2_p1[0], 41.50), sw2_p1], width=0.50)
    add_track("GND", "B.Cu", [(60.20, 41.50), (sw5_p1[0], 41.50)], width=0.50)
    add_track("GND", "B.Cu", [(sw3_p1[0], 41.50), sw3_p1], width=0.50)
    add_track("GND", "B.Cu", [(sw4_p1[0], 41.50), sw4_p1], width=0.50)
    add_track("GND", "B.Cu", [(sw5_p1[0], 41.50), sw5_p1], width=0.50)

    # Full B.Cu GND Copper Pour Zone (0.35mm clearance, thermal relief — fill with 'B' in KiCad or 'Shift+B' in EasyEDA Pro)
    out.append(f'''  (zone (net 1) (net_name "GND") (layer "B.Cu") (tstamp "{uid()}") (hatch edge 0.5)
    (connect_pads (clearance 0.35))
    (min_thickness 0.25)
    (fill (thermal_gap 0.4) (thermal_bridge_width 0.4))
    (polygon
      (pts
        (xy {BX0+0.6:.2f} {BY0+0.6:.2f})
        (xy {BX1-0.6:.2f} {BY0+0.6:.2f})
        (xy {BX1-0.6:.2f} {BY1-0.6:.2f})
        (xy {BX0+0.6:.2f} {BY1-0.6:.2f})
      )
    )
  )''')

    out.append(')')
    pcb_path = os.path.join(PROJ_DIR, "infalsus_6k.kicad_pcb")
    with open(pcb_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")

    return pads_record, tracks_record, vias_record, pcb_path


# ===================== 5. AUTOMATED GEOMETRIC DRC & CONNECTIVITY VERIFIER =====================
def seg_point_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    l2 = dx*dx + dy*dy
    if l2 < 1e-12:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1)*dx + (py - y1)*dy) / l2))
    return math.hypot(px - (x1 + t*dx), py - (y1 + t*dy))

def seg_seg_dist(a1, a2, b1, b2):
    # Check intersection first
    def ccw(p, q, r):
        return (r[1]-p[1])*(q[0]-p[0]) - (q[1]-p[1])*(r[0]-p[0])
    d1, d2 = ccw(a1, a2, b1), ccw(a1, a2, b2)
    d3, d4 = ccw(b1, b2, a1), ccw(b1, b2, a2)
    if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0)):
        return 0.0
    return min(
        seg_point_dist(a1[0], a1[1], b1[0], b1[1], b2[0], b2[1]),
        seg_point_dist(a2[0], a2[1], b1[0], b1[1], b2[0], b2[1]),
        seg_point_dist(b1[0], b1[1], a1[0], a1[1], a2[0], a2[1]),
        seg_point_dist(b2[0], b2[1], a1[0], a1[1], a2[0], a2[1]),
    )

def seg_aabb_dist(x1, y1, x2, y2, rx0, ry0, rx1, ry1):
    # Exact distance between line segment (x1,y1)-(x2,y2) and axis-aligned rectangle [rx0,rx1] x [ry0,ry1]
    def pt_in_box(x, y):
        return rx0 <= x <= rx1 and ry0 <= y <= ry1
    if pt_in_box(x1, y1) or pt_in_box(x2, y2):
        return 0.0
    edges = [
        ((rx0, ry0), (rx1, ry0)),
        ((rx1, ry0), (rx1, ry1)),
        ((rx1, ry1), (rx0, ry1)),
        ((rx0, ry1), (rx0, ry0)),
    ]
    return min(seg_seg_dist((x1, y1), (x2, y2), e0, e1) for e0, e1 in edges)

def run_drc(pads, tracks, vias):
    errors = []

    # 1. Track-to-Track clearance on same layer (different nets)
    for i in range(len(tracks)):
        t1 = tracks[i]
        for j in range(i + 1, len(tracks)):
            t2 = tracks[j]
            if t1["layer"] != t2["layer"] or t1["net"] == t2["net"]:
                continue
            d = seg_seg_dist((t1["x1"], t1["y1"]), (t1["x2"], t1["y2"]),
                             (t2["x1"], t2["y1"]), (t2["x2"], t2["y2"]))
            clr = d - 0.5 * (t1["w"] + t2["w"])
            if clr < 0.20:
                errors.append(f"TRACK-TRACK ({t1['layer']}): net {t1['net']} vs {t2['net']} clr={clr:.3f}mm")

    # 2. Track-to-Pad / Track-to-NPTH clearance (different nets, or NPTH net=0)
    for t in tracks:
        for p in pads:
            if t["layer"] not in p["layers"]:
                continue
            if p["net"] == t["net"] and p["net"] != 0:
                continue
            if p["kind"] in ("smd", "tht_oval"):
                d = seg_aabb_dist(t["x1"], t["y1"], t["x2"], t["y2"],
                                  p["x"] - 0.5 * p["w"], p["y"] - 0.5 * p["h"],
                                  p["x"] + 0.5 * p["w"], p["y"] + 0.5 * p["h"])
                clr = d - 0.5 * t["w"]
            else:
                d = seg_point_dist(p["x"], p["y"], t["x1"], t["y1"], t["x2"], t["y2"])
                pr = 0.5 * max(p["w"], p["h"])
                clr = d - 0.5 * t["w"] - pr
            if clr < 0.20:
                errors.append(f"TRACK-PAD ({t['layer']}): net {t['net']} vs {p['ref']}.{p['pad']}({p['kind']}) clr={clr:.3f}mm at ({p['x']},{p['y']})")

    # 3. Via-to-Pad & Via-to-Track (different nets)
    for v in vias:
        for p in pads:
            if p["net"] == v["net"] and p["net"] != 0:
                continue
            if p["kind"] in ("smd", "tht_oval"):
                dx = max(0.0, abs(v["x"] - p["x"]) - 0.5 * p["w"])
                dy = max(0.0, abs(v["y"] - p["y"]) - 0.5 * p["h"])
                clr = math.hypot(dx, dy) - 0.5 * v["size"]
            else:
                d = math.hypot(v["x"] - p["x"], v["y"] - p["y"])
                clr = d - 0.5 * v["size"] - 0.5 * max(p["w"], p["h"])
            if clr < 0.20:
                errors.append(f"VIA-PAD: via net {v['net']} vs {p['ref']}.{p['pad']} clr={clr:.3f}mm")
        for t in tracks:
            if t["net"] == v["net"]:
                continue
            d = seg_point_dist(v["x"], v["y"], t["x1"], t["y1"], t["x2"], t["y2"])
            clr = d - 0.5 * v["size"] - 0.5 * t["w"]
            if clr < 0.20:
                errors.append(f"VIA-TRACK: via net {v['net']} vs track net {t['net']} clr={clr:.3f}mm")

    # 4. Pad-to-Pad & Hole-to-Hole overlap check
    for i in range(len(pads)):
        p1 = pads[i]
        for j in range(i + 1, len(pads)):
            p2 = pads[j]
            if not (p1["layers"] & p2["layers"]):
                continue
            if p1["ref"] == p2["ref"]:
                continue  # intra-footprint clearances are verified by datasheet
            if p1["kind"] in ("smd", "tht_oval") and p2["kind"] in ("smd", "tht_oval"):
                dx = max(0.0, abs(p1["x"] - p2["x"]) - 0.5 * (p1["w"] + p2["w"]))
                dy = max(0.0, abs(p1["y"] - p2["y"]) - 0.5 * (p1["h"] + p2["h"]))
                clr = math.hypot(dx, dy)
            else:
                d = math.hypot(p1["x"] - p2["x"], p1["y"] - p2["y"])
                clr = d - 0.5 * max(p1["w"], p1["h"]) - 0.5 * max(p2["w"], p2["h"])
            if clr < 0.20:
                errors.append(f"PAD-PAD: {p1['ref']}.{p1['pad']} vs {p2['ref']}.{p2['pad']} clr={clr:.3f}mm")

    # 5. Board Edge Clearance check (all tracks >= 0.35mm, all pads >= 0.50mm inside BX0..BX1, BY0..BY1)
    for t in tracks:
        for x, y in ((t["x1"], t["y1"]), (t["x2"], t["y2"])):
            m = min(x - BX0, BX1 - x, y - BY0, BY1 - y) - 0.5 * t["w"]
            if m < 0.35:
                errors.append(f"EDGE-TRACK: net {t['net']} margin={m:.3f}mm at ({x},{y})")
    for p in pads:
        mx = min(p["x"] - BX0, BX1 - p["x"]) - 0.5 * p["w"]
        my = min(p["y"] - BY0, BY1 - p["y"]) - 0.5 * p["h"]
        m = min(mx, my)
        if m < 0.50:
            errors.append(f"EDGE-PAD: {p['ref']}.{p['pad']} margin={m:.3f}mm at ({p['x']},{p['y']})")

    # 5b. Internal U1 Cutout Edge Clearance check (tracks >= 0.35mm, pads/vias >= 0.50mm outside CUT_X0..X1, CUT_Y0..Y1)
    for t in tracks:
        d = seg_aabb_dist(t["x1"], t["y1"], t["x2"], t["y2"], CUT_X0, CUT_Y0, CUT_X1, CUT_Y1)
        m = d - 0.5 * t["w"]
        if m < 0.35:
            errors.append(f"CUTOUT-TRACK ({t['layer']}): net {t['net']} margin={m:.3f}mm")
    for p in pads:
        dx = max(0.0, max(CUT_X0 - (p["x"] + 0.5 * p["w"]), (p["x"] - 0.5 * p["w"]) - CUT_X1))
        dy = max(0.0, max(CUT_Y0 - (p["y"] + 0.5 * p["h"]), (p["y"] - 0.5 * p["h"]) - CUT_Y1))
        m = math.hypot(dx, dy)
        if m < 0.50:
            errors.append(f"CUTOUT-PAD: {p['ref']}.{p['pad']} margin={m:.3f}mm")
    for v in vias:
        dx = max(0.0, max(CUT_X0 - v["x"], v["x"] - CUT_X1))
        dy = max(0.0, max(CUT_Y0 - v["y"], v["y"] - CUT_Y1))
        m = math.hypot(dx, dy) - 0.5 * v["size"]
        if m < 0.50:
            errors.append(f"CUTOUT-VIA: net {v['net']} margin={m:.3f}mm")

    # 6. Full Netlist Connectivity Check (Union-Find over all pads, tracks, vias for nets 1..8)
    for nid, nname in NETS:
        if nid == 0:
            continue
        npads = [p for p in pads if p["net"] == nid]
        ntracks = [t for t in tracks if t["net"] == nid]
        nvias = [v for v in vias if v["net"] == nid]
        # Build nodes: pads + track endpoints + vias
        nodes = []
        for p in npads:
            nodes.append(("pad", p["x"], p["y"], p["layers"], f"{p['ref']}.{p['pad']}"))
        for v in nvias:
            nodes.append(("via", v["x"], v["y"], {"F.Cu", "B.Cu"}, "via"))
        for idx, t in enumerate(ntracks):
            nodes.append(("t", t["x1"], t["y1"], {t["layer"]}, f"t{idx}a"))
            nodes.append(("t", t["x2"], t["y2"], {t["layer"]}, f"t{idx}b"))

        parent = list(range(len(nodes)))
        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        # Connect track endpoints to each other
        base_t = len(npads) + len(nvias)
        for idx in range(len(ntracks)):
            union(base_t + 2*idx, base_t + 2*idx + 1)
        # Connect coincident points on shared copper layers (or point lying on a same-layer segment)
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                if nodes[i][3] & nodes[j][3]:
                    if math.hypot(nodes[i][1] - nodes[j][1], nodes[i][2] - nodes[j][2]) < 0.15:
                        union(i, j)
        for i in range(len(nodes)):
            for idx, t in enumerate(ntracks):
                if t["layer"] in nodes[i][3]:
                    if seg_point_dist(nodes[i][1], nodes[i][2], t["x1"], t["y1"], t["x2"], t["y2"]) < 0.15:
                        union(i, base_t + 2*idx)

        roots = {find(i) for i in range(len(npads))}
        if len(roots) != 1:
            errors.append(f"UNROUTED NET {nname}: {len(npads)} pads split into {len(roots)} disconnected islands!")

    return errors


# ===================== 6. EXACT 1:1 VISUAL VERIFICATION SVG =====================
def write_verification_svg(pads, tracks, vias):
    scale = 6.0  # 6 px per mm
    pad_m = 8.0
    w_mm = (BX1 - BX0) + 2 * pad_m
    h_mm = (BY1 - BY0) + 2 * pad_m
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm*scale:.0f}" height="{h_mm*scale:.0f}" viewBox="{BX0-pad_m:.2f} {BY0-pad_m:.2f} {w_mm:.2f} {h_mm:.2f}">',
        f'<rect x="{BX0-pad_m:.2f}" y="{BY0-pad_m:.2f}" width="{w_mm:.2f}" height="{h_mm:.2f}" fill="#0d1117"/>',
        # PCB board outline
        f'<rect x="{BX0:.2f}" y="{BY0:.2f}" width="{BX1-BX0:.2f}" height="{BY1-BY0:.2f}" rx="{BR:.2f}" fill="#103824" stroke="#facc15" stroke-width="0.35"/>',
    ]
    # Keycap ghost outlines
    for ref, label, net_name, nid, gp_pin, x_cad, y_up, u_w, has_stab in SWITCHES:
        kx, ky = to_kicad(x_cad, y_up)
        cw, ch = u_w * U - 0.8, U - 0.8
        svg.append(f'<rect x="{kx-cw/2:.2f}" y="{ky-ch/2:.2f}" width="{cw:.2f}" height="{ch:.2f}" fill="none" stroke="#94a3b8" stroke-width="0.18" stroke-dasharray="1.2 0.8" opacity="0.55"/>')
        svg.append(f'<rect x="{kx-7:.2f}" y="{ky-7:.2f}" width="14" height="14" fill="none" stroke="#cbd5e1" stroke-width="0.2" opacity="0.7"/>')
        svg.append(f'<text x="{kx:.2f}" y="{ky+5.5:.2f}" font-family="sans-serif" font-size="2.2" fill="#e2e8f0" text-anchor="middle">{ref} {label}</text>')

    # RP2040-Zero & Esc outlines + U1 Top-Open U-Notch
    ux, uy = to_kicad(RP_CAD[0], RP_CAD[1])
    svg.append(f'<path d="M {CUT_X0:.2f} {BY0-0.5:.2f} L {CUT_X0:.2f} {CUT_Y1-CUT_R:.2f} A {CUT_R:.2f} {CUT_R:.2f} 0 0 0 {CUT_X0+CUT_R:.2f} {CUT_Y1:.2f} L {CUT_X1-CUT_R:.2f} {CUT_Y1:.2f} A {CUT_R:.2f} {CUT_R:.2f} 0 0 0 {CUT_X1:.2f} {CUT_Y1-CUT_R:.2f} L {CUT_X1:.2f} {BY0-0.5:.2f} Z" fill="#0d1117" stroke="#facc15" stroke-width="0.32"/>')
    svg.append(f'<rect x="{ux-9:.2f}" y="{uy-12.55:.2f}" width="18" height="23.5" fill="rgba(30,64,120,0.22)" stroke="#60a5fa" stroke-width="0.25"/>')
    svg.append(f'<text x="{ux:.2f}" y="{uy+0.8:.2f}" font-family="sans-serif" font-size="1.9" fill="#93c5fd" text-anchor="middle">RP2040-Zero</text>')
    svg.append(f'<text x="{ux:.2f}" y="{uy+3.2:.2f}" font-family="sans-serif" font-size="1.45" fill="#facc15" text-anchor="middle">U-NOTCH {CUT_W:.1f}x{CUT_H:.1f}</text>')
    ex, ey = to_kicad(ESC_CAD[0], ESC_CAD[1])
    svg.append(f'<rect x="{ex-6:.2f}" y="{ey-6:.2f}" width="12" height="12" fill="rgba(180,60,40,0.25)" stroke="#fb923c" stroke-width="0.25"/>')
    svg.append(f'<text x="{ex:.2f}" y="{ey+0.8:.2f}" font-family="sans-serif" font-size="2.0" fill="#fdba74" text-anchor="middle">Esc</text>')

    # Copper tracks (B.Cu = bright blue, F.Cu = bright red/coral)
    for t in tracks:
        col = "#38bdf8" if t["layer"] == "B.Cu" else "#f87171"
        if t["net"] == 1:
            col = "#22d3ee"  # GND bright cyan on B.Cu
        svg.append(f'<line x1="{t["x1"]:.3f}" y1="{t["y1"]:.3f}" x2="{t["x2"]:.3f}" y2="{t["y2"]:.3f}" stroke="{col}" stroke-width="{t["w"]*1.4:.2f}" stroke-linecap="round"/>')

    # Pads & NPTH holes
    for p in pads:
        if p["kind"] == "npth":
            svg.append(f'<circle cx="{p["x"]:.3f}" cy="{p["y"]:.3f}" r="{p["drill"]/2:.3f}" fill="#05070a" stroke="#64748b" stroke-width="0.15"/>')
        elif p["kind"] == "smd":
            if "F.Cu" in p["layers"]:
                svg.append(f'<rect x="{p["x"]-p["w"]/2:.3f}" y="{p["y"]-p["h"]/2:.3f}" width="{p["w"]:.3f}" height="{p["h"]:.3f}" rx="0.25" fill="#f59e0b" stroke="#fef08a" stroke-width="0.12"/>')
            else:
                svg.append(f'<rect x="{p["x"]-p["w"]/2:.3f}" y="{p["y"]-p["h"]/2:.3f}" width="{p["w"]:.3f}" height="{p["h"]:.3f}" fill="#3b82f6" stroke="#bfdbfe" stroke-width="0.15"/>')
        elif p["kind"] == "tht_oval":
            svg.append(f'<rect x="{p["x"]-p["w"]/2:.3f}" y="{p["y"]-p["h"]/2:.3f}" width="{p["w"]:.3f}" height="{p["h"]:.3f}" rx="{p["h"]/2:.3f}" fill="#eab308" stroke="#fef08a" stroke-width="0.12"/>')
            svg.append(f'<circle cx="{p["x"]:.3f}" cy="{p["y"]:.3f}" r="{p["drill"]/2:.3f}" fill="#0d1117"/>')
        else:  # tht
            svg.append(f'<rect x="{p["x"]-p["w"]/2:.3f}" y="{p["y"]-p["h"]/2:.3f}" width="{p["w"]:.3f}" height="{p["h"]:.3f}" rx="0.6" fill="#eab308" stroke="#fef08a" stroke-width="0.12"/>')
            svg.append(f'<circle cx="{p["x"]:.3f}" cy="{p["y"]:.3f}" r="{p["drill"]/2:.3f}" fill="#0d1117"/>')

    # Vias
    for v in vias:
        svg.append(f'<circle cx="{v["x"]:.3f}" cy="{v["y"]:.3f}" r="{v["size"]/2:.3f}" fill="#fde047" stroke="#ffffff" stroke-width="0.12"/>')
        svg.append(f'<circle cx="{v["x"]:.3f}" cy="{v["y"]:.3f}" r="{v["drill"]/2:.3f}" fill="#0d1117"/>')

    # Legend
    svg.append(f'<text x="{BX0:.2f}" y="{BY1+5.2:.2f}" font-family="sans-serif" font-size="2.4" fill="#e2e8f0">In Falsus 6K+Esc v2.0 PCB (139.5 x 66.0 mm) | Red = F.Cu | Blue = B.Cu | Cyan = GND | Amber = F.Cu SMD | Yellow = Edge.Cuts</text>')
    svg.append('</svg>')

    svg_path = os.path.join(OUT_ROOT, "pcb_verification.svg")
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write("\n".join(svg))
    return svg_path


def write_kicad_zip():
    zip_path = os.path.join(OUT_ROOT, "infalsus_6k_kicad.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for fn in ("infalsus_6k.kicad_pro", "infalsus_6k.kicad_sch", "infalsus_6k.kicad_pcb"):
            full = os.path.join(PROJ_DIR, fn)
            zf.write(full, os.path.join("infalsus_6k", fn))
    return zip_path


if __name__ == "__main__":
    write_kicad_pro()
    write_kicad_sch()
    pads, tracks, vias, pcb_path = build_pcb()
    svg_path = write_verification_svg(pads, tracks, vias)
    zip_path = write_kicad_zip()
    errors = run_drc(pads, tracks, vias)
    print(f"KiCad Project generated in: {PROJ_DIR}")
    print(f"  KiCad ZIP bundle: {zip_path}")
    print(f"  Board size: {BX1 - BX0:.2f} x {BY1 - BY0:.2f} mm")
    print(f"  Pads/Holes: {len(pads)}, Tracks: {len(tracks)}, Vias: {len(vias)}")
    print(f"  Verification SVG: {svg_path}")
    if errors:
        print("DRC ERRORS FOUND:")
        for e in errors:
            print("  !", e)
        raise SystemExit(1)
    else:
        print("AUTOMATED DRC & NETLIST CONNECTIVITY CHECK: 0 ERRORS (100% PASS)!")
