#!/usr/bin/env python3
"""
In Falsus 6K+Esc Custom Rhythm Game Keyboard — CNC-Style Solid CAD Generator (v2)
Uses `manifold3d` (exact C++ CSG solid kernel — guaranteed 0 non-manifold edges!)

Generates:
  1. pcb_outline.dxf             — Frozen 139.5 x 66.0 mm PCB outline + 5x M2 holes
  2. plate_1.6mm_fr4.dxf         — Backup 1.6mm FR4 plate DXF
  3. counterweight_2mm.dxf       — Optional 110 x 40 x 2.0mm no-hole counterweight DXF
  4. case_bottom_0deg_fdm_flat.stl — CNC-style flush bottom case (R4.5 corners, 0.6mm base chamfer,
                                     0.5mm waist shadow-line chamfer, 5x circular gusseted M2x6 bosses,
                                     4x hidden 40-deg internal snap pockets, side pry notches, 14mm USB-C bay)
  5. plate_1.6mm_pla.stl         — Smooth R2.5 1.6mm solid PLA/PETG switch plate (14.15mm FDM cutouts,
                                     2u Cherry/Owlab PCB stab pockets, circular M2 & Esc holes)
  6. top_cover_pla.stl           — 100% FLUSH top case (pre-flipped face-down, 0 supports!):
                                     R4.5 corners, 1.0mm 45-deg CNC top chamfers, lush curved 3.0x5.4mm
                                     anti-digging front palm bevel, chamfered R1.8 keycap windows,
                                     circular chamfered Esc finger well, circular BOOT pinhole,
                                     internal alignment tongue + 4x independent 8.3mm PETG cantilever clips!

Run via:
  uv run --with manifold3d --with numpy python3 cad/generate_cad.py
"""

import math
import os
import struct
import numpy as np
import manifold3d as m3d

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.environ.get("STL_OUT_DIR", os.path.join(REPO_ROOT, "dist", "stl"))
os.makedirs(OUT_DIR, exist_ok=True)

U = 19.05

# ===================== FROZEN PCB & HARDWARE SPEC (DO NOT CHANGE!) =====================
PCB_X0, PCB_X1 = -3.00, 136.50   # width = 139.50 mm
PCB_Y0, PCB_Y1 = -51.00, 15.00   # height = 66.00 mm
PCB_R = 2.50

# Flush CNC-style two-piece enclosure exterior (148.50 x 77.50 x 17.50 mm)
OUT_X0, OUT_X1 = -7.50, 141.00   # width = 148.50 mm (4.5mm solid perimeter walls L/R)
OUT_Y0, OUT_Y1 = -57.50, 20.00   # depth = 77.50 mm (6.5mm front palm wall, 5.0mm rear wall)
OUT_R = 4.50                     # smooth anti-scratch vertical corner radius

WALL_OUT = 2.30                  # outer flush shell thickness at parting line Z=11.5
Z_FLOOR = 3.30                   # solid floor thickness (M2x6 bore stops at Z=2.60 -> 2.60mm uncut!)
Z_PCB_BOT = 7.50                 # PCB bottom rests on 5 circular bosses (4.20mm cavity below PCB)
Z_SPLIT = 11.50                  # 100% flush parting waist between bottom & top case
Z_DECK_BOT = 15.50               # underside of top deck (clears RP2040 USB-C 13.3mm by 2.2mm!)
Z_TOP = 17.50                    # finished top surface (2.0mm solid top deck)

# Key centers (cx, cy, u_width, has_2u_stab, name)
KEYS = [
    (2.250 * U,   0.000 * U, 1.00, False, "A"),
    (3.250 * U,   0.000 * U, 1.00, False, "S"),
    (4.250 * U,   0.000 * U, 1.00, False, "D"),
    (5.250 * U,   0.000 * U, 1.00, False, "F"),
    (1.125 * U,  -1.000 * U, 2.25, True,  "LShift"),
    (5.625 * U,  -2.000 * U, 2.75, True,  "Space"),
]

ESC_POS = (4.50, 6.00)           # 12x12x6mm vertical tactile switch (top @ Z=15.10mm)
BOOT_POS = (18.50, 5.00)         # RP2040-Zero BOOTSEL button
RP_X0, RP_X1 = 13.50, 31.50
RP_Y0, RP_Y1 = -8.50, 15.00

# Generous USB-C port bay (clears bulky/braided plugs 14.0mm wide!)
USBC_X0, USBC_X1 = 15.50, 29.50
USBC_Z0 = 8.20

# 5x M2 mounting holes (frozen — matches ordered JLCPCB board!)
MOUNT_HOLES = [
    (4.50,    -5.00),
    (4.50,   -45.50),
    (68.00,  -47.00),
    (130.00, -19.05),
    (130.00,   8.00),
]

# 4x Hidden internal cantilever snap-fit clip X zones (2 front + 2 back, clear of USB-C & corners!)
CLIP_FRONT_X = [(28.0, 44.0), (90.0, 106.0)]   # 16mm wide spring arms
CLIP_BACK_X  = [(50.0, 66.0), (96.0, 112.0)]

# Hidden fingernail pry groove on left & right waist
PRY_Y0, PRY_Y1 = -27.0, -11.0

# Optional counterweight plate DXF
CW_X0, CW_X1 = 12.00, 122.00
CW_Y0, CW_Y1 = -41.00, -1.00


# ===================== 2D POLYGON & 3D SOLID HELPERS =====================
def rounded_rect_pts(x0, y0, x1, y1, r, segs=12):
    """CCW 2D rounded rectangle polygon."""
    r = min(r, (x1 - x0) * 0.49, (y1 - y0) * 0.49)
    if r <= 1e-5:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    pts = []
    corners = [
        (x1 - r, y0 + r, -math.pi / 2, 0.0),
        (x1 - r, y1 - r, 0.0, math.pi / 2),
        (x0 + r, y1 - r, math.pi / 2, math.pi),
        (x0 + r, y0 + r, math.pi, 1.5 * math.pi),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def extrude_poly(pts, z0, z1):
    cs = m3d.CrossSection([pts])
    return m3d.Manifold.extrude(cs, z1 - z0).translate([0.0, 0.0, z0])


def loft_rounded_rect_layers(layers, segs=12):
    """
    Build a watertight lofted solid through a list of (z, x0, y0, x1, y1, r) slices!
    Every slice has the exact same vertex count (4*(segs+1)), producing crisp,
    watertight chamfers, curved front palm bevels, and tapered holes with 0 slivers!
    """
    rings = []
    for z, x0, y0, x1, y1, r in layers:
        pts = rounded_rect_pts(x0, y0, x1, y1, r, segs=segs)
        rings.append([(x, y, z) for x, y in pts])
    n = len(rings[0])
    verts = []
    for ring in rings:
        verts.extend(ring)
    # Center points for clean bottom and top fan caps
    bot_c = (0.5 * (layers[0][1] + layers[0][3]), 0.5 * (layers[0][2] + layers[0][4]), layers[0][0])
    top_c = (0.5 * (layers[-1][1] + layers[-1][3]), 0.5 * (layers[-1][2] + layers[-1][4]), layers[-1][0])
    bot_idx = len(verts)
    verts.append(bot_c)
    top_idx = len(verts)
    verts.append(top_c)

    tris = []
    # Side quads between consecutive layers
    for k in range(len(rings) - 1):
        b0 = k * n
        b1 = (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            tris.append([b0 + i, b0 + j, b1 + j])
            tris.append([b0 + i, b1 + j, b1 + i])
    # Bottom cap (CW when viewed from +Z -> outward -Z normal)
    for i in range(n):
        j = (i + 1) % n
        tris.append([bot_idx, j, i])
    # Top cap (CCW when viewed from +Z -> outward +Z normal)
    top_base = (len(rings) - 1) * n
    for i in range(n):
        j = (i + 1) % n
        tris.append([top_idx, top_base + i, top_base + j])

    mesh = m3d.Mesh(
        vert_properties=np.array(verts, dtype=np.float32),
        tri_verts=np.array(tris, dtype=np.uint32),
    )
    solid = m3d.Manifold(mesh)
    assert solid.status() == m3d.Error.NoError, f"Loft error: {solid.status()}"
    return solid


def cyl(cx, cy, z0, z1, r_bot, r_top=None, segs=40):
    if r_top is None:
        r_top = r_bot
    return m3d.Manifold.cylinder(z1 - z0, r_bot, r_top, segs).translate([cx, cy, z0])


def box(x0, y0, z0, x1, y1, z1):
    return m3d.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def rounded_rect_pts_2r(x0, y0, x1, y1, r_front, r_back, segs=12):
    """CCW 2D rounded rectangle with separate radii for front (y0) and back (y1) corners."""
    rf = min(r_front, (x1 - x0) * 0.49, (y1 - y0) * 0.49)
    rb = min(r_back, (x1 - x0) * 0.49, (y1 - y0) * 0.49)
    pts = []
    corners = [
        (x1 - rf, y0 + rf, -math.pi / 2, 0.0, rf),
        (x1 - rb, y1 - rb, 0.0, math.pi / 2, rb),
        (x0 + rb, y1 - rb, math.pi / 2, math.pi, rb),
        (x0 + rf, y0 + rf, math.pi, 1.5 * math.pi, rf),
    ]
    for cx, cy, a0, a1, r in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def loft_rounded_rect_layers_2r(layers, segs=12):
    """Loft through list of (z, x0, y0, x1, y1, r_front, r_back) slices."""
    rings = []
    for z, x0, y0, x1, y1, rf, rb in layers:
        pts = rounded_rect_pts_2r(x0, y0, x1, y1, rf, rb, segs=segs)
        rings.append([(x, y, z) for x, y in pts])
    n = len(rings[0])
    verts = []
    for ring in rings:
        verts.extend(ring)
    bot_c = (0.5 * (layers[0][1] + layers[0][3]), 0.5 * (layers[0][2] + layers[0][4]), layers[0][0])
    top_c = (0.5 * (layers[-1][1] + layers[-1][3]), 0.5 * (layers[-1][2] + layers[-1][4]), layers[-1][0])
    bot_idx = len(verts); verts.append(bot_c)
    top_idx = len(verts); verts.append(top_c)
    tris = []
    for k in range(len(rings) - 1):
        b0, b1 = k * n, (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            tris.append([b0 + i, b0 + j, b1 + j])
            tris.append([b0 + i, b1 + j, b1 + i])
    for i in range(n):
        j = (i + 1) % n
        tris.append([bot_idx, j, i])
    top_base = (len(rings) - 1) * n
    for i in range(n):
        j = (i + 1) % n
        tris.append([top_idx, top_base + i, top_base + j])
    solid = m3d.Manifold(m3d.Mesh(
        vert_properties=np.array(verts, dtype=np.float32),
        tri_verts=np.array(tris, dtype=np.uint32),
    ))
    assert solid.status() == m3d.Error.NoError, f"Loft2r error: {solid.status()}"
    return solid


def loft_yz_prism(y0, y1, xz_profile):
    """Extrude a 2D (x, z) CCW polygon along Y from y0 to y1 (for Left/Right snap hooks/pockets!)."""
    cs = m3d.CrossSection([xz_profile])
    m = m3d.Manifold.extrude(cs, y1 - y0)
    # Map (u=x, v=z, w=y_off) -> X'=u, Y'=y0+w, Z'=v -> det = -1, so reverse winding or flip!
    # Use X'=u, Y'=y1-w, Z'=v -> det = +1!
    mat = np.array([
        [1.0,  0.0,  0.0, 0.0],
        [0.0,  0.0, -1.0, y1],
        [0.0,  1.0,  0.0, 0.0],
    ], dtype=np.float64)
    return m.transform(mat)


def loft_xz_prism(x0, x1, yz_profile):
    """Extrude a 2D (y, z) CCW polygon along X from x0 to x1 (for exact 40-deg snap hooks/pockets!)."""
    # CrossSection is in XY plane; extrude along Z then rotate into YZ-extruded-along-X!
    # Map (u=y, v=z) -> after extrude along w in [0, x1-x0]:
    # We want world (X = x0 + w, Y = u, Z = v).
    cs = m3d.CrossSection([yz_profile])
    m = m3d.Manifold.extrude(cs, x1 - x0)
    # Apply linear transform: X' = w + x0, Y' = u, Z' = v -> det = +1!
    # Matrix rows for [u, v, w, 1]:
    # X' = 0*u + 0*v + 1*w + x0
    # Y' = 1*u + 0*v + 0*w + 0
    # Z' = 0*u + 1*v + 0*w + 0
    mat = np.array([
        [0.0, 0.0, 1.0, x0],
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ], dtype=np.float64)
    return m.transform(mat)


def export_manifold_stl(solid, stl_path, header_text):
    assert solid.status() == m3d.Error.NoError, f"Non-manifold solid: {solid.status()}"
    mesh = solid.to_mesh()
    verts = mesh.vert_properties[:, :3]
    tris = mesh.tri_verts
    v0 = verts[tris[:, 0]]
    v1 = verts[tris[:, 1]]
    v2 = verts[tris[:, 2]]
    normals = np.cross(v1 - v0, v2 - v0)
    lens = np.linalg.norm(normals, axis=1, keepdims=True)
    lens = np.where(lens < 1e-12, 1.0, lens)
    normals = normals / lens

    n_tri = len(tris)
    with open(stl_path, "wb") as f:
        f.write(header_text.encode("ascii")[:80].ljust(80, b"\x00"))
        f.write(struct.pack("<I", n_tri))
        # Fast packed binary STL write
        dtype = np.dtype([
            ("n", "<f4", (3,)),
            ("v0", "<f4", (3,)),
            ("v1", "<f4", (3,)),
            ("v2", "<f4", (3,)),
            ("attr", "<u2"),
        ])
        buf = np.empty(n_tri, dtype=dtype)
        buf["n"] = normals
        buf["v0"] = v0
        buf["v1"] = v1
        buf["v2"] = v2
        buf["attr"] = 0
        f.write(buf.tobytes())

    bb = solid.bounding_box()  # (minx, miny, minz, maxx, maxy, maxz)
    vol_cm3 = solid.volume() / 1000.0
    print(f"STL generated: {os.path.basename(stl_path)}")
    print(f"  Dims: {bb[3]-bb[0]:.2f} x {bb[4]-bb[1]:.2f} x {bb[5]-bb[2]:.2f} mm | "
          f"Tris: {n_tri} | Genus: {solid.genus()} | Status: {solid.status()} | "
          f"Vol: {vol_cm3:.2f} cm^3 (PETG ~{vol_cm3*1.27:.1f}g)")
    return stl_path


# ===================== 1. CNC-STYLE FLUSH BOTTOM CASE =====================
def generate_bottom_case():
    # Outer shell with 0.6mm 45-deg bottom chamfer (0 supports) and 0.5mm 45-deg top waist shadow-line chamfer!
    outer_layers = [
        (0.00,         OUT_X0 + 0.60, OUT_Y0 + 0.60, OUT_X1 - 0.60, OUT_Y1 - 0.60, OUT_R - 0.60),
        (0.60,         OUT_X0,        OUT_Y0,        OUT_X1,        OUT_Y1,        OUT_R),
        (Z_SPLIT - 0.50, OUT_X0,      OUT_Y0,        OUT_X1,        OUT_Y1,        OUT_R),
        (Z_SPLIT,      OUT_X0 + 0.50, OUT_Y0 + 0.50, OUT_X1 - 0.50, OUT_Y1 - 0.50, OUT_R - 0.50),
    ]
    body = loft_rounded_rect_layers(outer_layers, segs=14)

    # Interior open cavity (leaves 2.30mm thick outer flush wall all around for internal tongue & snap pockets!)
    # Floor solid Z = 0..3.30mm; cavity Z = 3.30..12.00mm
    in_x0 = OUT_X0 + WALL_OUT     # -5.20 (PCB starts at -3.00 -> 2.20mm for tongue + flex!)
    in_x1 = OUT_X1 - WALL_OUT     # 138.70 (PCB ends at 136.50 -> 2.20mm)
    in_y0 = OUT_Y0 + WALL_OUT     # -55.20 (PCB starts at -51.00 -> 4.20mm for front palm bevel & front clips!)
    in_y1 = OUT_Y1 - WALL_OUT     # 17.70 (PCB ends at 15.00 -> 2.70mm for back clips!)
    in_r = OUT_R - WALL_OUT       # 2.20 mm
    cavity = extrude_poly(rounded_rect_pts(in_x0, in_y0, in_x1, in_y1, in_r, segs=12), Z_FLOOR, Z_SPLIT + 1.0)
    body = body - cavity

    # 5x Circular gusseted M2x6 bosses (Ø6.2mm top, Ø7.8mm flared base, Ø1.65mm X1C self-tapping bore + 45-deg lead-in!)
    for mx, my in MOUNT_HOLES:
        boss = cyl(mx, my, Z_FLOOR - 0.2, Z_PCB_BOT, 3.10, 3.10, segs=36)
        gusset = cyl(mx, my, Z_FLOOR - 0.2, Z_FLOOR + 1.30, 3.90, 3.10, segs=36)
        body = body + boss + gusset
    for mx, my in MOUNT_HOLES:
        # M2x6 self-tapping pilot bore: Ø1.65mm CAD (~Ø1.55mm printed on X1C -> crisp 0.22mm thread bite in PETG!)
        # 4.9mm deep into boss+floor (stops at Z=2.60 -> 2.60mm uncut solid floor below; 0.5mm clearance for 4.4mm screw tip!)
        bore = cyl(mx, my, 2.60, Z_PCB_BOT + 0.1, 0.825, 0.825, segs=32)
        lead = cyl(mx, my, Z_PCB_BOT - 0.45, Z_PCB_BOT + 0.1, 0.825, 1.30, segs=32)
        body = body - bore - lead

    # 4x Hidden internal 40-deg dual-ramp snap-fit pockets carved 0.55mm into the 2.30mm outer wall (1.75mm left!)
    # 0-support geometry: top & bottom roofs slope at ~40 deg (0.55mm run over 0.65mm rise!)
    pocket_d = 0.55
    for x0, x1 in CLIP_FRONT_X:
        # Carved into front inner wall at y = in_y0 (-55.20), extending -Y to -55.75
        prof = [
            (in_y0 + 0.20, 7.60),
            (in_y0 + 0.20, 9.70),
            (in_y0,        9.70),
            (in_y0 - pocket_d, 9.05),
            (in_y0 - pocket_d, 8.25),
            (in_y0,        7.60),
        ]
        body = body - loft_xz_prism(x0 - 0.6, x1 + 0.6, prof)

    for x0, x1 in CLIP_BACK_X:
        # Carved into back inner wall at y = in_y1 (+17.70), extending +Y to +18.25
        prof = [
            (in_y1 - 0.20, 7.60),
            (in_y1,        7.60),
            (in_y1 + pocket_d, 8.25),
            (in_y1 + pocket_d, 9.05),
            (in_y1,        9.70),
            (in_y1 - 0.20, 9.70),
        ]
        body = body - loft_xz_prism(x0 - 0.6, x1 + 0.6, prof)

    # Rear USB-C open-top U-slot (14.0mm wide, Z >= 8.20mm, 0 supports!)
    usbc_cut = box(USBC_X0, in_y1 - 0.5, USBC_Z0, USBC_X1, OUT_Y1 + 1.0, Z_SPLIT + 1.0)
    body = body - usbc_cut

    # Subtle left & right waist fingernail pry grooves (0.7mm deep, 45-deg bottom -> 0 supports!)
    # At top rim Z = 10.8..11.5 on outer left/right edge
    pry_l = loft_rounded_rect_layers([
        (Z_SPLIT - 0.70, OUT_X0 - 0.5, PRY_Y0 + 0.7, OUT_X0 + 0.1, PRY_Y1 - 0.7, 0.2),
        (Z_SPLIT + 0.20, OUT_X0 - 0.5, PRY_Y0,       OUT_X0 + 1.0, PRY_Y1,       0.2),
    ], segs=4)
    pry_r = loft_rounded_rect_layers([
        (Z_SPLIT - 0.70, OUT_X1 - 0.1, PRY_Y0 + 0.7, OUT_X1 + 0.5, PRY_Y1 - 0.7, 0.2),
        (Z_SPLIT + 0.20, OUT_X1 - 1.0, PRY_Y0,       OUT_X1 + 0.5, PRY_Y1,       0.2),
    ], segs=4)
    body = body - pry_l - pry_r

    return export_manifold_stl(
        body,
        os.path.join(OUT_DIR, "case_bottom_0deg_fdm_flat.stl"),
        "In Falsus 6K+Esc v2 CNC Flush Bottom Case (0-Support FDM PETG/PLA)",
    )


# ===================== 2. SMOOTH 1.6MM SOLID PLA/PETG SWITCH PLATE =====================
PLATE_PILLARS = [
    # (cx, cy, radius_mm)
    (117.50,   8.00, 2.80),  # P1 Top-Right (between F and H5, >6.6mm clear of H5 & >7.6mm clear of F)
    (130.00, -41.00, 2.80),  # P2 Bottom-Right (right of Space stab, >4.1mm clear of stab & >16mm clear of H4)
    ( 21.43, -43.50, 2.80),  # P3 Bottom-Left (below LShift, >11mm clear of H2 & LShift)
    ( 38.00,  11.00, 2.50),  # P4 Top-Left of ASDF (above A, >2.8mm clear of RP2040 & >1.4mm clear of A)
]
PLATE_PILLAR_H = 3.35   # standard MX gap 3.40mm minus 0.05mm FDM margin (never lifts switches off PCB!)


def generate_plate_stl():
    px0, px1 = PCB_X0 + 0.25, PCB_X1 - 0.25  # -2.75 .. 136.25 (139.00 mm)
    py0, py1 = PCB_Y0 + 0.25, PCB_Y1 - 0.25  # -50.75 .. 14.75 (65.50 mm)
    plate = extrude_poly(rounded_rect_pts(px0, py0, px1, py1, PCB_R - 0.2, segs=12), 0.0, 1.60)

    sw_h = 14.15 / 2.0  # 7.075mm FDM compensated MX cutout
    for cx, cy, w, stab, name in KEYS:
        plate = plate - box(cx - sw_h, cy - sw_h, -0.5, cx + sw_h, cy + sw_h, 2.2)
        if stab:
            # Generous FDM-friendly 2u PCB screw-in stabilizer cutouts (no plate-mount side slot,
            # keeping continuous 1.12mm vertical switch-frame walls anchored solidly to the main plate!):
            # - Main housing + front wire-clip ears: 7.80mm wide (cx±8.20..16.00), down to cy-10.50mm
            # - Upper tall brass-nut collar tab: 5.70mm wide (cx±9.10..14.80) up to cy+9.60mm
            plate = plate - box(cx - 16.00, cy - 10.50, -0.5, cx - 8.20, cy + 6.90, 2.2)
            plate = plate - box(cx + 8.20,  cy - 10.50, -0.5, cx + 16.00, cy + 6.90, 2.2)
            plate = plate - box(cx - 14.80, cy + 6.50,  -0.5, cx - 9.10, cy + 9.60, 2.2)
            plate = plate - box(cx + 9.10,  cy + 6.50,  -0.5, cx + 14.80, cy + 9.60, 2.2)

    # Merged top-left Esc (12x12x6mm full square body!) + RP2040-Zero top-open clearance bay
    # Clears 4.3mm tall 12x12 Esc base (no left-side plate lift!) & RP2040-Zero + header pins cleanly
    esc_bay = box(px0 - 2.0, -0.70, -0.5, 11.50, py1 + 2.0, 2.2)
    rp_cut = extrude_poly(rounded_rect_pts(11.20, RP_Y0 - 0.95, RP_X1 + 1.2, py1 + 2.0, 1.2, segs=8), -0.5, 2.2)
    plate = plate - esc_bay - rp_cut

    # 5x Circular M2 screwdriver/washer-head clearance holes (Ø6.2mm)
    for mx, my in MOUNT_HOLES:
        plate = plate - cyl(mx, my, -0.5, 2.2, 3.10, 3.10, segs=32)

    # 4x Underside leveling support pillars (Z = -3.35 .. 0.00mm, touching bare PCB solder mask!)
    for sx, sy, sr in PLATE_PILLARS:
        plate = plate + cyl(sx, sy, -PLATE_PILLAR_H, 0.20, sr, sr, segs=32)

    # Pre-flip 180 deg around X axis (y_mid = -18.00, z_top = 1.60) so flat plate top sits at Z=0 on PEI bed
    # and the 4 leveling pillars point straight UP -> 100% 0-SUPPORT FDM printing!
    # Inverse in 3D viewer: y_world = -36.00 - y_stl, z_world = 14.10 - z_stl
    y_mid = 0.5 * (py0 + py1)  # -18.00
    flip_mat = np.array([
        [1.0,  0.0,  0.0, 0.0],
        [0.0, -1.0,  0.0, 2.0 * y_mid],
        [0.0,  0.0, -1.0, 1.60],
    ], dtype=np.float64)
    plate_print = plate.transform(flip_mat)

    return export_manifold_stl(
        plate_print,
        os.path.join(OUT_DIR, "plate_1.6mm_pla.stl"),
        "In Falsus 6K+Esc v3 1.6mm Plate + 4x 3.35mm Pillars (Pre-Flipped 0-Support)",
    )


# ===================== 3. CNC-STYLE FLUSH TOP CASE WITH HIDDEN CANTILEVER CLIPS =====================
def generate_top_cover():
    """
    100% Flush Top Case (Z = 11.50 .. 17.50 mm outer body + internal alignment tongue & 4x cantilever clips).
    Pre-flipped upside-down around X-axis (top deck Z=17.50 sits flat at Z_print=0.0 on PEI bed -> 0 SUPPORTS!).
    Overhang audit (upside-down):
      - Left/Right/Back top chamfers: 1.0mm @ 45 deg -> 0 supports!
      - Front anti-digging curved palm bevel: 45° -> 36° -> 22° -> 10° (3.05mm run x 5.40mm rise) -> 0 supports!
      - Keycap windows: 1.0mm @ 45 deg inner chamfer -> 0 supports!
      - Circular Esc finger well: 1.4mm @ 45 deg funnel chamfer -> 0 supports!
      - 4x 8.3mm independent PETG cantilever arms w/ 40-deg dual-ramp hooks -> 0 supports!
    """
    # Outer shell lofted from Z_SPLIT (11.50) to Z_TOP (17.50)
    # Waist micro-chamfer 0.5mm at Z=11.50..12.00 matches bottom case -> crisp 1.0mm V-groove accent!
    # Front edge sweeps inward smoothly from Z=12.10 up to Z=17.50 (convex arc, EVERY step <= 45 deg!)
    outer_layers = [
        (Z_SPLIT,        OUT_X0 + 0.50, OUT_Y0 + 0.50, OUT_X1 - 0.50, OUT_Y1 - 0.50, OUT_R - 0.50),
        (Z_SPLIT + 0.50, OUT_X0,        OUT_Y0,        OUT_X1,        OUT_Y1,        OUT_R),
        (12.10,          OUT_X0,        OUT_Y0,        OUT_X1,        OUT_Y1,        OUT_R),
        # Front palm bevel begins (10 deg -> 22 deg -> 36 deg -> 42 deg; L/R/Back stay vertical until Z=16.50!)
        (13.50,          OUT_X0,        OUT_Y0 + 0.25, OUT_X1,        OUT_Y1,        OUT_R),
        (14.95,          OUT_X0,        OUT_Y0 + 0.85, OUT_X1,        OUT_Y1,        OUT_R),
        (16.30,          OUT_X0,        OUT_Y0 + 1.85, OUT_X1,        OUT_Y1,        OUT_R),
        (16.50,          OUT_X0,        OUT_Y0 + 2.00, OUT_X1,        OUT_Y1,        OUT_R),
        # Top CNC 0.90mm x 42-deg perimeter chamfer (exact concentric radius shrink -> <=42 deg at ALL corners!)
        (Z_TOP,          OUT_X0 + 0.90, OUT_Y0 + 2.90, OUT_X1 - 0.90, OUT_Y1 - 0.90, OUT_R - 0.90),
    ]
    top = loft_rounded_rect_layers(outer_layers, segs=14)

    # Hollow out interior cavity below top deck (Z = 11.40 .. 15.50)
    # Match Bottom Case inner opening (in_x0 = -5.20 .. 138.70, in_y0 = -55.20 .. 17.70)
    in_x0 = OUT_X0 + WALL_OUT     # -5.20
    in_x1 = OUT_X1 - WALL_OUT     # 138.70
    in_y0 = OUT_Y0 + WALL_OUT     # -55.20
    in_y1 = OUT_Y1 - WALL_OUT     # 17.70
    in_r = OUT_R - WALL_OUT       # 2.20

    # Keep front wall solid inside bevel above Z=13.5 so front curve has full thickness (>2.3mm!)
    cav_layers = [
        (Z_SPLIT - 0.20, in_x0, in_y0,        in_x1, in_y1, in_r),
        (13.50,          in_x0, in_y0,        in_x1, in_y1, in_r),
        (Z_DECK_BOT,     in_x0, in_y0 + 1.50, in_x1, in_y1, in_r),
    ]
    top = top - loft_rounded_rect_layers(cav_layers, segs=12)

    # ---- INTERNAL ALIGNMENT TONGUE + 4x INDEPENDENT 8.3mm PETG CANTILEVER SNAP CLIPS ----
    # Outer face of tongue sits 0.20mm inside Bottom Case outer wall -> smooth alignment, zero wiggle!
    SLIP = 0.20
    TONGUE_T = 1.40
    tx0, tx1 = in_x0 + SLIP, in_x1 - SLIP               # -5.00 .. 138.50
    ty0, ty1 = in_y0 + SLIP, in_y1 - SLIP               # -55.00 .. 17.50
    tr_out = max(0.8, in_r - SLIP)
    ix0, ix1 = tx0 + TONGUE_T, tx1 - TONGUE_T           # -3.60 .. 137.10 (clears PCB -3.0..136.5!)
    iy0, iy1 = ty0 + TONGUE_T, ty1 - TONGUE_T           # -53.60 .. 16.10 (clears PCB -51.0..15.0!)
    tr_in = max(0.5, tr_out - TONGUE_T)

    # Continuous alignment tongue ring (Z = 9.30 .. 15.60mm; joins underside of top deck cleanly!)
    tongue_outer = extrude_poly(rounded_rect_pts(tx0, ty0, tx1, ty1, tr_out, segs=12), 9.30, Z_DECK_BOT + 0.1)
    tongue_inner = extrude_poly(rounded_rect_pts(ix0, iy0, ix1, iy1, tr_in, segs=12), 9.10, Z_DECK_BOT + 0.3)
    tongue = tongue_outer - tongue_inner

    # Cut vertical relief slots around all 4 cantilever clips + USB-C zone on the alignment tongue
    # so the 4 clips flex completely independently (1.6mm isolation slot on left & right of each clip!)
    for x0, x1 in CLIP_FRONT_X:
        tongue = tongue - box(x0 - 1.6, ty0 - 0.5, 9.0, x1 + 1.6, iy0 + 0.5, Z_DECK_BOT - 0.1)
    for x0, x1 in CLIP_BACK_X:
        tongue = tongue - box(x0 - 1.6, iy1 - 0.5, 9.0, x1 + 1.6, ty1 + 0.5, Z_DECK_BOT - 0.1)
    # Remove tongue at rear USB-C port bay
    tongue = tongue - box(USBC_X0 - 1.0, iy1 - 0.5, 9.0, USBC_X1 + 1.0, OUT_Y1 + 1.0, Z_DECK_BOT + 0.2)
    top = top + tongue

    # Build the 4 independent 8.3mm cantilevered PETG spring arms (Z = 7.20 .. 15.60mm)
    # with 0.65mm proud outward 40-deg dual-ramp snap hooks (0.45mm net engagement into bottom pockets!)
    hook_out = 0.65
    for x0, x1 in CLIP_FRONT_X:
        # Arm body spans y in [ty0, iy0] = [-55.00, -53.60], hook protrudes -Y to -55.65!
        prof = [
            (ty0,            Z_DECK_BOT + 0.1),
            (ty0,            9.55),
            (ty0 - hook_out, 8.95),
            (ty0 - hook_out, 8.25),
            (ty0,            7.65),
            (ty0,            7.20),
            (iy0,            7.20),
            (iy0,            Z_DECK_BOT + 0.1),
        ]
        top = top + loft_xz_prism(x0, x1, prof)

    for x0, x1 in CLIP_BACK_X:
        # Arm body spans y in [iy1, ty1] = [16.10, 17.50], hook protrudes +Y to +18.15!
        prof = [
            (iy1,            Z_DECK_BOT + 0.1),
            (iy1,            7.20),
            (ty1,            7.20),
            (ty1,            7.65),
            (ty1 + hook_out, 8.25),
            (ty1 + hook_out, 8.95),
            (ty1,            9.55),
            (ty1,            Z_DECK_BOT + 0.1),
        ]
        top = top + loft_xz_prism(x0, x1, prof)

    # ---- CHAMFERED KEYCAP WINDOWS (R1.8mm inner corners + 1.0mm x 45-deg CNC top bevel!) ----
    def chamfered_window(x0, y0, x1, y1, r=1.80, ch=1.00):
        return loft_rounded_rect_layers([
            (Z_DECK_BOT - 0.5, x0,      y0,      x1,      y1,      r),
            (Z_TOP - ch,       x0,      y0,      x1,      y1,      r),
            (Z_TOP + 0.2,      x0 - ch - 0.2, y0 - ch - 0.2, x1 + ch + 0.2, y1 + ch + 0.2, r + ch + 0.2),
        ], segs=10)

    # ASDF + LShift windows (+1.1mm clearance around keycap bases)
    top = top - chamfered_window(32.30, -10.50, 110.60, 10.60, r=1.80, ch=1.00)
    top = top - chamfered_window(-1.10, -29.65,  43.95, -8.50, r=1.80, ch=1.00)
    # Clean bridge blend where LShift & A meet (remove narrow 0.1mm sliver)
    top = top - chamfered_window(32.30, -11.00,  43.95, -8.00, r=0.80, ch=1.00)
    # Space 2.75u window
    top = top - chamfered_window(79.90, -48.70, 134.45, -27.50, r=2.00, ch=1.00)

    # ---- CIRCULAR RECESSED ESC FINGER WELL (Ø12.2mm + 1.4mm 45-deg machined funnel!) ----
    esc_hole = cyl(ESC_POS[0], ESC_POS[1], Z_DECK_BOT - 0.5, Z_TOP + 0.2, 6.10, 6.10, segs=48)
    esc_funnel = cyl(ESC_POS[0], ESC_POS[1], Z_TOP - 1.40, Z_TOP + 0.2, 6.10, 7.70, segs=48)
    top = top - esc_hole - esc_funnel

    # ---- CIRCULAR BOOTSEL PINHOLE (Ø3.2mm + 0.6mm 45-deg top chamfer) ----
    boot_hole = cyl(BOOT_POS[0], BOOT_POS[1], Z_DECK_BOT - 0.5, Z_TOP + 0.2, 1.60, 1.60, segs=32)
    boot_ch = cyl(BOOT_POS[0], BOOT_POS[1], Z_TOP - 0.60, Z_TOP + 0.2, 1.60, 2.40, segs=32)
    top = top - boot_hole - boot_ch

    # ---- REAR USB-C RECESSED PORT BAY (cuts outer 2.3mm back bezel cleanly -> 0 supports, fits thick plugs!) ----
    # Note: top deck STILL covers Y = 15.0..17.70 directly over the RP2040-Zero!
    usbc_rear = box(USBC_X0, in_y1, Z_SPLIT - 0.5, USBC_X1, OUT_Y1 + 1.0, Z_TOP + 0.5)
    top = top - usbc_rear

    # ---- MATCHING UPPER HALF OF LEFT/RIGHT WAIST FINGERNAIL PRY GROOVE (0 supports!) ----
    pry_l = loft_rounded_rect_layers([
        (Z_SPLIT - 0.20, OUT_X0 - 0.5, PRY_Y0,       OUT_X0 + 1.0, PRY_Y1,       0.2),
        (Z_SPLIT + 0.70, OUT_X0 - 0.5, PRY_Y0 + 0.7, OUT_X0 + 0.1, PRY_Y1 - 0.7, 0.2),
    ], segs=4)
    pry_r = loft_rounded_rect_layers([
        (Z_SPLIT - 0.20, OUT_X1 - 1.0, PRY_Y0,       OUT_X1 + 0.5, PRY_Y1,       0.2),
        (Z_SPLIT + 0.70, OUT_X1 - 0.1, PRY_Y0 + 0.7, OUT_X1 + 0.5, PRY_Y1 - 0.7, 0.2),
    ], segs=4)
    top = top - pry_l - pry_r

    # Pre-flip 180 deg around X axis so top surface (Z=17.50) sits flat at Z=0 on PEI build plate!
    # Exact inverse in 3D viewer: y_asm = 2*Y_MID - y_stl, z_asm = Z_TOP - z_stl (where Y_MID = -18.75, Z_TOP = 17.50)
    y_mid = 0.5 * (OUT_Y0 + OUT_Y1)  # -18.75
    flip_mat = np.array([
        [1.0,  0.0,  0.0, 0.0],
        [0.0, -1.0,  0.0, 2.0 * y_mid],
        [0.0,  0.0, -1.0, Z_TOP],
    ], dtype=np.float64)
    top_print = top.transform(flip_mat)

    return export_manifold_stl(
        top_print,
        os.path.join(OUT_DIR, "top_cover_pla.stl"),
        "In Falsus 6K+Esc v2 CNC Flush Top Case (Pre-Flipped Face-Down 0-Support)",
    )


# ===================== 4 & 5. PALM-REST + GIANT COUNTERWEIGHT VAULT EDITION =====================
PALM_Y0 = -115.00                # extends 57.5mm forward from keyboard waist Y=-57.50 (total 148.5 x 135.0 mm)
PALM_DEG = 6.0                   # gentle 6.0-deg ergonomic palm rest slope
PALM_RAD = math.radians(PALM_DEG)
PALM_CA, PALM_SA = math.cos(PALM_RAD), math.sin(PALM_RAD)
PALM_U_MAX = -0.35               # crisp 0.35mm CNC shadow gap in front of keyboard top cover
PALM_U_MIN = -(abs(PALM_Y0) - abs(OUT_Y0)) / PALM_CA  # -57.8167mm -> flush at world Y=-115.00!
PALM_W_TOP = 2.80                # solid palm rest lid thickness (top @ Z=14.25mm rear -> 8.24mm front)
PALM_FLOOR_Z = 2.20              # 2.2mm solid floor (11 layers PETG) -> up to 9.3mm internal counterweight depth!

# 4x Hidden cantilever snap clips for Palm Lid (staggered away from keyboard clips [28..44] & [90..106]!)
PALM_REAR_CLIP_X = [(10.0, 24.0), (110.0, 124.0)]
PALM_SIDE_CLIP_U = (-28.0, -14.0)
PALM_PRY_X0, PALM_PRY_X1 = 59.0, 75.0  # hidden front-center fingernail pry groove

# Rigid transform from Palm Lid local (x, u, w) -> World (X, Y, Z)
M_PALM_TO_WORLD = np.array([
    [1.0,  0.0,      0.0,      0.0],
    [0.0,  PALM_CA, -PALM_SA,  OUT_Y0],
    [0.0,  PALM_SA,  PALM_CA,  Z_SPLIT],
], dtype=np.float64)


def _build_bottom_core(front_y0, front_bottom_chamfer=True):
    """Build the shared CNC bottom shell rear keyboard bay (Y: front_y0 .. OUT_Y1, Z: 0..11.50)."""
    in_x0 = OUT_X0 + WALL_OUT
    in_x1 = OUT_X1 - WALL_OUT
    in_y0 = OUT_Y0 + WALL_OUT
    in_y1 = OUT_Y1 - WALL_OUT
    in_r = OUT_R - WALL_OUT

    if front_bottom_chamfer:
        outer_layers = [
            (0.00,           OUT_X0 + 0.60, OUT_Y0 + 0.60, OUT_X1 - 0.60, OUT_Y1 - 0.60, OUT_R - 0.60, OUT_R - 0.60),
            (0.60,           OUT_X0,        OUT_Y0,        OUT_X1,        OUT_Y1,        OUT_R,        OUT_R),
            (Z_SPLIT - 0.50, OUT_X0,        OUT_Y0,        OUT_X1,        OUT_Y1,        OUT_R,        OUT_R),
            (Z_SPLIT,        OUT_X0 + 0.50, OUT_Y0 + 0.50, OUT_X1 - 0.50, OUT_Y1 - 0.50, OUT_R - 0.50, OUT_R - 0.50),
        ]
    else:
        # Seamless join to palm rest at Y = OUT_Y0: straight rear-side corners at front_y0
        outer_layers = [
            (0.00,           OUT_X0 + 0.60, front_y0,      OUT_X1 - 0.60, OUT_Y1 - 0.60, 0.20, OUT_R - 0.60),
            (0.60,           OUT_X0,        front_y0,      OUT_X1,        OUT_Y1,        0.20, OUT_R),
            (Z_SPLIT - 0.50, OUT_X0,        front_y0,      OUT_X1,        OUT_Y1,        0.20, OUT_R),
            (Z_SPLIT,        OUT_X0 + 0.50, front_y0 + 0.30, OUT_X1 - 0.50, OUT_Y1 - 0.50, 0.20, OUT_R - 0.50),
        ]
    body = loft_rounded_rect_layers_2r(outer_layers, segs=14)

    # Rear PCB cavity
    cavity = extrude_poly(rounded_rect_pts(in_x0, in_y0, in_x1, in_y1, in_r, segs=12), Z_FLOOR, Z_SPLIT + 1.0)
    body = body - cavity

    # 5x Circular gusseted M2x6 bosses (Ø6.2mm top, Ø7.8mm flared base, Ø1.65mm X1C bore)
    for mx, my in MOUNT_HOLES:
        body = body + cyl(mx, my, Z_FLOOR - 0.2, Z_PCB_BOT, 3.10, 3.10, segs=36)
        body = body + cyl(mx, my, Z_FLOOR - 0.2, Z_FLOOR + 1.30, 3.90, 3.10, segs=36)
    for mx, my in MOUNT_HOLES:
        body = body - cyl(mx, my, 2.60, Z_PCB_BOT + 0.1, 0.825, 0.825, segs=32)
        body = body - cyl(mx, my, Z_PCB_BOT - 0.45, Z_PCB_BOT + 0.1, 0.825, 1.30, segs=32)

    # 4x Hidden keyboard snap pockets
    pocket_d = 0.55
    for x0, x1 in CLIP_FRONT_X:
        prof = [
            (in_y0 + 0.20, 7.60), (in_y0 + 0.20, 9.70), (in_y0, 9.70),
            (in_y0 - pocket_d, 9.05), (in_y0 - pocket_d, 8.25), (in_y0, 7.60),
        ]
        body = body - loft_xz_prism(x0 - 0.6, x1 + 0.6, prof)
    for x0, x1 in CLIP_BACK_X:
        prof = [
            (in_y1 - 0.20, 7.60), (in_y1, 7.60), (in_y1 + pocket_d, 8.25),
            (in_y1 + pocket_d, 9.05), (in_y1, 9.70), (in_y1 - 0.20, 9.70),
        ]
        body = body - loft_xz_prism(x0 - 0.6, x1 + 0.6, prof)

    # Rear USB-C open-top U-slot + left/right keyboard waist pry notches
    body = body - box(USBC_X0, in_y1 - 0.5, USBC_Z0, USBC_X1, OUT_Y1 + 1.0, Z_SPLIT + 1.0)
    pry_l = loft_rounded_rect_layers([
        (Z_SPLIT - 0.70, OUT_X0 - 0.5, PRY_Y0 + 0.7, OUT_X0 + 0.1, PRY_Y1 - 0.7, 0.2),
        (Z_SPLIT + 0.20, OUT_X0 - 0.5, PRY_Y0,       OUT_X0 + 1.0, PRY_Y1,       0.2),
    ], segs=4)
    pry_r = loft_rounded_rect_layers([
        (Z_SPLIT - 0.70, OUT_X1 - 0.1, PRY_Y0 + 0.7, OUT_X1 + 0.5, PRY_Y1 - 0.7, 0.2),
        (Z_SPLIT + 0.20, OUT_X1 - 1.0, PRY_Y0,       OUT_X1 + 0.5, PRY_Y1,       0.2),
    ], segs=4)
    return body - pry_l - pry_r


def generate_bottom_palmrest():
    """
    Monolithic CNC Bottom Chassis with Integrated 6-deg Sloped Palm Rest & Giant Isolated Counterweight Vault!
      - Footprint: 148.50 x 135.00 mm (fits X1 Carbon 256x256 bed with room to spare!)
      - Rear bay: 100% identical to compact bottom case (shares top_cover_pla.stl & plate_1.6mm_pla.stl!)
      - Solid 2.30mm internal bulkhead isolates PCB completely from Front Counterweight Vault
      - Front Counterweight Vault: ~143.9 x 54.5 mm (usable ~138 x 48 mm, depth 3.3..9.3mm -> 200~400g+ capacity!)
      - 100% 0-support upright FDM printing (flat bottom Z=0, sloped top rim has 0-deg overhang, 40-deg snap pockets!)
    """
    # 1. Rear keyboard section (seamless join at Y = OUT_Y0 = -57.50)
    rear = _build_bottom_core(OUT_Y0, front_bottom_chamfer=False)

    # 2. Front palm-rest solid prism (Y: PALM_Y0 .. OUT_Y0 + 0.3, Z: 0 .. 15.0, R4.5 front corners, 0.6mm base chamfer)
    palm_raw = loft_rounded_rect_layers_2r([
        (0.00,  OUT_X0 + 0.60, PALM_Y0 + 0.60, OUT_X1 - 0.60, OUT_Y0 + 0.50, OUT_R - 0.60, 0.20),
        (0.60,  OUT_X0,        PALM_Y0,        OUT_X1,        OUT_Y0 + 0.50, OUT_R,        0.20),
        (15.00, OUT_X0,        PALM_Y0,        OUT_X1,        OUT_Y0 + 0.50, OUT_R,        0.20),
    ], segs=14)

    # Intersect palm_raw with tilted 6-deg waist slab (w <= 0 with matching 0.5mm 45-deg waist chamfer!)
    waist_clip = loft_rounded_rect_layers_2r([
        (-16.00, OUT_X0 - 1.0,  PALM_U_MIN - 1.0, OUT_X1 + 1.0,  0.80, OUT_R,        0.20),
        (-0.50,  OUT_X0,        PALM_U_MIN,       OUT_X1,        0.80, OUT_R,        0.20),
        (0.00,   OUT_X0 + 0.50, PALM_U_MIN + 0.50, OUT_X1 - 0.50, 0.80, OUT_R - 0.50, 0.20),
    ], segs=14).transform(M_PALM_TO_WORLD)
    # Strictly cap Z <= Z_SPLIT so palm_outer never pokes above keyboard parting line Z=11.50!
    z_cap = box(OUT_X0 - 2.0, PALM_Y0 - 2.0, -1.0, OUT_X1 + 2.0, OUT_Y0 + 1.0, Z_SPLIT)
    palm_outer = (palm_raw ^ waist_clip) ^ z_cap

    # Union seamlessly with rear keyboard chassis!
    body = rear + palm_outer

    # 3. Carve Giant Isolated Front Counterweight Vault!
    # Vertical walls inside outer shell: X in [-5.20..138.70], Y in [-112.70..-57.85], floor Z = PALM_FLOOR_Z (2.20mm)
    in_x0, in_x1 = OUT_X0 + WALL_OUT, OUT_X1 - WALL_OUT   # -5.20 .. 138.70 (143.9mm wide!)
    vy0 = PALM_Y0 + WALL_OUT                              # -112.70
    vy1 = OUT_Y0 - 0.35                                   # -57.85 (leaves >=2.65mm solid bulkhead to PCB cavity -55.20!)
    vault_vert = extrude_poly(rounded_rect_pts_2r(in_x0, vy0, in_x1, vy1, OUT_R - WALL_OUT, 1.0, segs=12), PALM_FLOOR_Z, 15.0)
    # Also ensure upper tilted throat matches Palm Lid alignment tongue + 5.4mm cantilever clip travel cleanly!
    throat_loc = extrude_poly(
        rounded_rect_pts_2r(in_x0, PALM_U_MIN + WALL_OUT, in_x1, PALM_U_MAX, OUT_R - WALL_OUT, 0.6, segs=12),
        -6.2, 2.0
    ).transform(M_PALM_TO_WORLD)
    # Keep solid floor >= PALM_FLOOR_Z
    floor_keep = box(OUT_X0 - 2.0, PALM_Y0 - 2.0, -1.0, OUT_X1 + 2.0, OUT_Y0 + 1.0, PALM_FLOOR_Z)
    body = body - (vault_vert + (throat_loc - floor_keep))

    # 4. Carve 4x Hidden 40-deg Internal Snap Pockets for Palm Lid (in exact Palm Lid local frame!)
    pd = 0.50
    # 2 Rear pockets on bulkhead front face (at u = PALM_U_MAX = -0.35, carving +u by 0.50mm -> u = +0.15)
    for x0, x1 in PALM_REAR_CLIP_X:
        prof = [
            (PALM_U_MAX - 0.30, -5.00),
            (PALM_U_MAX,        -5.00),
            (PALM_U_MAX + pd,   -4.40),
            (PALM_U_MAX + pd,   -3.60),
            (PALM_U_MAX,        -3.00),
            (PALM_U_MAX - 0.30, -3.00),
        ]
        body = body - loft_xz_prism(x0 - 0.6, x1 + 0.6, prof).transform(M_PALM_TO_WORLD)

    # 2 Side pockets on Left (in_x0=-5.20) & Right (in_x1=138.70) inner walls (leaving 1.80mm solid exterior!)
    su0, su1 = PALM_SIDE_CLIP_U
    prof_l = [
        (in_x0 + 0.30, -4.85),
        (in_x0 + 0.30, -2.95),
        (in_x0,        -2.95),
        (in_x0 - pd,   -3.55),
        (in_x0 - pd,   -4.25),
        (in_x0,        -4.85),
    ]
    prof_r = [
        (in_x1 - 0.30, -4.85),
        (in_x1,        -4.85),
        (in_x1 + pd,   -4.25),
        (in_x1 + pd,   -3.55),
        (in_x1,        -2.95),
        (in_x1 - 0.30, -2.95),
    ]
    body = body - loft_yz_prism(su0 - 0.6, su1 + 0.6, prof_l).transform(M_PALM_TO_WORLD)
    body = body - loft_yz_prism(su0 - 0.6, su1 + 0.6, prof_r).transform(M_PALM_TO_WORLD)

    # 5. Subtle Front-Center Waist Fingernail Pry Groove (for 1-second counterweight access, 0 supports!)
    pry_f = loft_rounded_rect_layers([
        (-0.70, PALM_PRY_X0 + 0.7, PALM_U_MIN - 0.5, PALM_PRY_X1 - 0.7, PALM_U_MIN + 0.1, 0.2),
        ( 0.20, PALM_PRY_X0,       PALM_U_MIN - 0.5, PALM_PRY_X1,       PALM_U_MIN + 1.0, 0.2),
    ], segs=4).transform(M_PALM_TO_WORLD)
    body = body - pry_f

    return export_manifold_stl(
        body,
        os.path.join(OUT_DIR, "case_bottom_palmrest.stl"),
        "In Falsus 6K+Esc v2 CNC Palm-Rest Bottom Case + Giant Weight Vault (0-Support)",
    )


def generate_palm_lid():
    """
    Flush Snap-On Palm Rest Lid (`palm_lid_pla.stl`), pre-flipped 100% FLAT FACE-DOWN on PEI bed!
      - ZERO stair-stepping on palm surface (silky PEI matte finish!)
      - ZERO supports (all outer chamfers <= 42 deg, all 4 cantilever clips grow vertically w/ 40-deg hooks!)
      - Rounded anti-digging front lip + continuous 0.5mm CNC waist chamfer
      - Pops open in 1 second via hidden front-center pry groove to tune 0g..400g+ counterweights!
    """
    # Build in local (x, u, w) frame where w = 0 is parting plane, w = PALM_W_TOP (2.80mm) is flat palm surface!
    lid = loft_rounded_rect_layers_2r([
        (0.00,        OUT_X0 + 0.50, PALM_U_MIN + 0.50, OUT_X1 - 0.50, PALM_U_MAX - 0.25, OUT_R - 0.50, 0.50),
        (0.50,        OUT_X0,        PALM_U_MIN,        OUT_X1,        PALM_U_MAX,        OUT_R,        0.60),
        (1.60,        OUT_X0,        PALM_U_MIN + 0.75, OUT_X1,        PALM_U_MAX,        OUT_R,        0.60),
        (PALM_W_TOP,  OUT_X0 + 0.90, PALM_U_MIN + 1.80, OUT_X1 - 0.90, PALM_U_MAX - 0.75, OUT_R - 0.90, 0.60),
    ], segs=14)

    # Internal alignment lip (w = -1.60 .. +0.30, 0.20mm radial slip fit inside Bottom Case outer wall)
    SLIP = 0.20
    T_LIP = 1.30
    tx0 = OUT_X0 + WALL_OUT + SLIP           # -5.00
    tx1 = OUT_X1 - WALL_OUT - SLIP           # 138.50
    tu0 = PALM_U_MIN + WALL_OUT + SLIP       # -55.32
    tu1 = PALM_U_MAX - SLIP                  # -0.55
    trf = max(0.8, OUT_R - WALL_OUT - SLIP)

    lip_out = extrude_poly(rounded_rect_pts_2r(tx0, tu0, tx1, tu1, trf, 0.6, segs=12), -1.60, 0.40)
    lip_in  = extrude_poly(rounded_rect_pts_2r(tx0 + T_LIP, tu0 + T_LIP, tx1 - T_LIP, tu1 - T_LIP, max(0.4, trf - T_LIP), 0.4, segs=12), -1.80, 0.60)
    lip = lip_out - lip_in

    # Cut 1.6mm isolation gaps around all 4 cantilever clips so they flex independently!
    for x0, x1 in PALM_REAR_CLIP_X:
        lip = lip - box(x0 - 1.6, tu1 - T_LIP - 0.5, -2.0, x1 + 1.6, tu1 + 0.5, 0.2)
    su0, su1 = PALM_SIDE_CLIP_U
    lip = lip - box(tx0 - 0.5, su0 - 1.6, -2.0, tx0 + T_LIP + 0.5, su1 + 1.6, 0.2)
    lip = lip - box(tx1 - T_LIP - 0.5, su0 - 1.6, -2.0, tx1 + 0.5, su1 + 1.6, 0.2)
    lid = lid + lip

    # 4x Independent PETG Cantilever Snap Clips (0.60mm outward 40-deg hooks -> 0.40mm net click!)
    hook = 0.60
    for x0, x1 in PALM_REAR_CLIP_X:
        # Arm in u ∈ [tu1 - T_LIP, tu1], hook protrudes +u to tu1 + 0.60 = +0.05 (inside pocket up to +0.15!)
        prof = [
            (tu1 - T_LIP,  0.40),
            (tu1 - T_LIP, -5.40),
            (tu1,         -5.40),
            (tu1,         -4.90),
            (tu1 + hook,  -4.35),
            (tu1 + hook,  -3.65),
            (tu1,         -3.10),
            (tu1,          0.40),
        ]
        lid = lid + loft_xz_prism(x0, x1, prof)

    # Left & Right side cantilever arms (L = 5.6mm, hook protrudes outward by 0.60mm)
    prof_l = [
        (tx0,          0.40),
        (tx0,         -3.05),
        (tx0 - hook,  -3.60),
        (tx0 - hook,  -4.20),
        (tx0,         -4.75),
        (tx0,         -5.20),
        (tx0 + T_LIP, -5.20),
        (tx0 + T_LIP,  0.40),
    ]
    prof_r = [
        (tx1 - T_LIP,  0.40),
        (tx1 - T_LIP, -5.20),
        (tx1,         -5.20),
        (tx1,         -4.75),
        (tx1 + hook,  -4.20),
        (tx1 + hook,  -3.60),
        (tx1,         -3.05),
        (tx1,          0.40),
    ]
    lid = lid + loft_yz_prism(su0, su1, prof_l) + loft_yz_prism(su0, su1, prof_r)

    # Matching upper half of Front-Center fingernail pry groove
    pry_f = loft_rounded_rect_layers([
        (-0.20, PALM_PRY_X0,       PALM_U_MIN - 0.5, PALM_PRY_X1,       PALM_U_MIN + 1.0, 0.2),
        ( 0.70, PALM_PRY_X0 + 0.7, PALM_U_MIN - 0.5, PALM_PRY_X1 - 0.7, PALM_U_MIN + 0.1, 0.2),
    ], segs=4)
    lid = lid - pry_f

    # Pre-flip 180 deg around X axis so flat palm surface (w = PALM_W_TOP) sits at Z_print = 0.0 on PEI bed!
    # Inverse in 3D viewer: u_loc = 2*U_MID - y_stl, w_loc = PALM_W_TOP - z_stl, then apply M_PALM_TO_WORLD!
    u_mid = 0.5 * (PALM_U_MIN + PALM_U_MAX)
    flip_mat = np.array([
        [1.0,  0.0,  0.0, 0.0],
        [0.0, -1.0,  0.0, 2.0 * u_mid],
        [0.0,  0.0, -1.0, PALM_W_TOP],
    ], dtype=np.float64)
    lid_print = lid.transform(flip_mat)

    return export_manifold_stl(
        lid_print,
        os.path.join(OUT_DIR, "palm_lid_pla.stl"),
        "In Falsus 6K+Esc v2 Flush Snap-On Palm Rest Lid (Print Face-Down 0-Support)",
    )


if __name__ == "__main__":
    print("=== Generating v2 CNC-Style Flush 0-Support Enclosure STLs (manifold3d) ===")
    generate_bottom_case()
    generate_plate_stl()
    generate_top_cover()
    generate_bottom_palmrest()
    generate_palm_lid()
    print("All v2 Compact + Palm-Rest STLs generated and verified watertight (NoError)!")
