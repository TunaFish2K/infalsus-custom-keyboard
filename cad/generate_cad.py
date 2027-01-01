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

import argparse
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
BOOT_POS  = (18.00, -1.80)       # RP2040-Zero BOOTSEL button (exact Waveshare STEP: Pin5 (22.50,2.45) + (-4.50,-4.25))
RESET_POS = (27.00, -1.80)       # RP2040-Zero RESET button   (exact Waveshare STEP: Pin5 (22.50,2.45) + (+4.50,-4.25))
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

# PLA & PETG dual-friendly low-strain snap-fit parameters (max bending strain 1.30%~1.42% < PLA 1.5% yield!):
#   - Longer effective lever arm (hook center Z=6.70mm, L_eff = 8.4~8.8mm) + 1.22mm solid 3-perimeter wall (0.4mm nozzle)
#   - Deeper 0.55mm net engagement (hook_out=0.75mm - SLIP=0.20mm) inside 0.65mm pocket (0.10mm seated clearance!)
#   - 41-43 deg dual ramps -> 100% 0-support FDM printing!
CLIP_T = 1.22
CLIP_HOOK_OUT = 0.75
POCKET_D = 0.65
POCKET_Z = (5.50, 6.25, 7.15, 7.90)   # (bot_start, flat_bot, flat_top, top_end) -> 40.9-deg ramps
HOOK_Z   = (5.15, 5.60, 6.30, 7.10, 7.80)  # (arm_tip, ramp_bot, flat_bot, flat_top, ramp_top) -> 43-deg ramps

# Hidden fingernail pry groove on left & right waist
PRY_Y0, PRY_Y1 = -27.0, -11.0

# Optional counterweight plate DXF
CW_X0, CW_X1 = 12.00, 122.00
CW_Y0, CW_Y1 = -41.00, -1.00

# 6x Recessed anti-slip foot pockets on bottom face (for ubiquitous Taobao Ø15x2.0mm flat black 3M silicone pads!)
# 1.0mm deep recess hides 100% of adhesive & lower half of silicone; 1.0mm clean silicone protrudes!
FOOT_RECESS_R = 7.80   # Ø15.6mm CAD (+0.6mm diametral margin for Ø15.0mm die-cut pads)
FOOT_RECESS_D = 1.00   # 1.00mm deep (leaves >=1.45mm solid floor in palm vault & >=2.30mm in PCB bay!)
FEET_COMPACT = [
    (  6.00,   9.00), ( 66.75,   9.00), (116.00,   9.00),
    ( 19.00, -46.50), ( 85.00, -46.50), (127.00, -46.50),
]
FEET_PALM = [
    (  6.00,   9.00), ( 66.75,   9.00), (116.00,   9.00),
    (  6.00, -103.00), ( 66.75, -103.00), (127.00, -103.00),
]

# Kailh PG151101S11 hotswap socket anti-popout support anvils on bottom case floor:
# Kailh black plastic body bottom sits at Z = 7.50 - 1.80 = 5.70mm; anvil stops at Z = 5.30mm (0.40mm safety gap ->
# absorbs PCB ±0.16mm + FDM Z ±0.10mm + solder fillet so PCB never rocks, yet catches sockets safely during switch press!)
SOCKET_ANVIL_Z = 5.30


def _add_socket_anvils(body):
    """Add 6x Kailh 1511 underside support anvils (Z_FLOOR .. SOCKET_ANVIL_Z) directly under black plastic housings."""
    # In CAD Y_up, Kailh Pin 1 barrel = (cx - 3.81, cy + 2.54), Pin 2 barrel = (cx + 2.54, cy + 5.08)
    # Clears solder pads (>=0.38mm), center stem (>=0.48mm), 5-pin legs (>=1.5mm), stabs (>6mm) & M2 bosses (>20mm)!
    for cx, cy, w, stab, name in KEYS:
        p1x, p1y = cx - 3.81, cy + 2.54
        p2x, p2y = cx + 2.54, cy + 5.08
        c1 = cyl(p1x, p1y, Z_FLOOR - 0.2, SOCKET_ANVIL_Z, 2.05, 2.05, segs=28)
        c2 = cyl(p2x, p2y, Z_FLOOR - 0.2, SOCKET_ANVIL_Z, 2.05, 2.05, segs=28)
        # CCW diagonal bridge connecting the two barrels directly under the Kailh plastic body
        dx, dy = p2x - p1x, p2y - p1y
        L = math.hypot(dx, dy)
        nx, ny = -dy / L * 1.55, dx / L * 1.55
        bridge_pts = [(p1x - nx, p1y - ny), (p2x - nx, p2y - ny), (p2x + nx, p2y + ny), (p1x + nx, p1y + ny)]
        bridge = extrude_poly(bridge_pts, Z_FLOOR - 0.2, SOCKET_ANVIL_Z)
        body = body + c1 + c2 + bridge
    return body


def _cut_foot_recesses(body, feet_coords):
    """Carve 1.0mm deep Ø15.6mm circular recesses into bottom face (Z=0) for Ø15x2mm 3M silicone foot pads."""
    for fx, fy in feet_coords:
        body = body - cyl(fx, fy, -0.20, FOOT_RECESS_D, FOOT_RECESS_R, FOOT_RECESS_R, segs=36)
    return body


def _d_shape_cs(x0, x_arc_c, y0, y1, segs=24):
    """2D CrossSection of a right-rounded D-shape: flat left edge x0, semicircular right cap centered at x_arc_c."""
    r = 0.5 * (y1 - y0)
    yc = 0.5 * (y0 + y1)
    rect = m3d.CrossSection.square([x_arc_c - x0, y1 - y0]).translate([x0, y0])
    circ = m3d.CrossSection.circle(r, segs).translate([x_arc_c, yc])
    return rect + circ


def _engraved_glyph(char, cx, cy, z0, z1):
    """
    Crisp FDM-optimized geometric sans-serif recessed glyph ('B' or 'R') in assembly coords (+X right, +Y up).
    Height = 4.00mm, Width = 2.90mm, uniform stroke = 0.65mm (>=1.6x 0.4mm nozzle), internal counters >= 1.025mm!
    """
    if char == "B":
        # Upper bowl (slightly narrower for optical balance) & lower bowl (full width), both 0.65mm uniform stroke
        top_outer = _d_shape_cs(-1.45, 0.1875, -0.325, 2.00)
        top_inner = _d_shape_cs(-0.80, 0.1875,  0.325, 1.35)
        bot_outer = _d_shape_cs(-1.45, 0.2875, -2.00,  0.325)
        bot_inner = _d_shape_cs(-0.80, 0.2875, -1.35, -0.325)
        cs = (top_outer - top_inner) + (bot_outer - bot_inner)
    elif char == "R":
        stem = m3d.CrossSection.square([0.65, 4.00]).translate([-1.45, -2.00])
        bowl_outer = _d_shape_cs(-1.45, 0.2875, -0.325, 2.00)
        bowl_inner = _d_shape_cs(-0.80, 0.2875,  0.325, 1.35)
        # Flat-footed diagonal leg (0.65mm perpendicular thickness, bottom flush at y = -2.00)
        leg_pts = [(-0.22, -0.10), (0.50, -0.10), (1.45, -2.00), (0.72, -2.00)]
        # Ensure CCW winding
        leg = m3d.CrossSection([list(reversed(leg_pts))])
        cs = stem + (bowl_outer - bowl_inner) + leg
    else:
        raise ValueError(f"Unsupported glyph: {char}")
    return m3d.Manifold.extrude(cs.translate([cx, cy]), z1 - z0).translate([0.0, 0.0, z0])


def _cut_boot_reset_features(top):
    """Cut dual Ø3.4mm BOOT & RESET pinholes + 0.40mm (2-layer) recessed 'B' & 'R' labels cleanly above each hole."""
    for label, (bx, by) in (("B", BOOT_POS), ("R", RESET_POS)):
        pin_hole = cyl(bx, by, Z_DECK_BOT - 0.5, Z_TOP + 0.2, 1.70, 1.70, segs=32)
        pin_ch = cyl(bx, by, Z_TOP - 0.50, Z_TOP + 0.2, 1.70, 2.40, segs=32)
        glyph = _engraved_glyph(label, bx, by + 5.60, Z_TOP - 0.40, Z_TOP + 0.20)  # y = +1.80 .. +5.80 (1.40mm above chamfer!)
        top = top - pin_hole - pin_ch - glyph
    return top


def _add_usbc_cradle(top):
    """
    Add internal 0-support inverted-U USB-C anti-torque saddle inside top cover (clears BOTH flat & +0.70mm tilted PCB!):
      - Inner width 10.80mm (X=17.10..27.90, ±0.61mm on Waveshare 9.58mm / ±0.93mm on narrow clones)
      - 1.60mm solid 4-perimeter cheeks (X=15.50..17.10 & 27.90..29.50, Y=8.40..14.50 -> recessed 0.92mm behind plug bay!)
      - Roof tie-bridge at Z=14.55 (+1.11mm above flat USB-C 13.44mm & +0.41mm above unfiled tilted 14.14mm!)
      - Cheeks descend to Z=11.40 with 0.50mm 45-deg bottom inner lead-in chamfers (self-centering, 100% 0-support!)
    """
    y0, y1 = 8.40, 14.50
    z_bot, z_ch, z_roof, z_top = 11.40, 11.90, 14.55, Z_DECK_BOT + 0.25
    # Roof tie-bridge fusing left & right cheeks solidly into top deck
    roof = box(15.50, y0, z_roof, 29.50, y1, z_top)
    # Left cheek with 0.50mm 45-deg inner bottom lead-in chamfer (CCW XZ profile extruded along Y)
    left_prof = [
        (15.50, z_bot), (16.60, z_bot), (17.10, z_ch),
        (17.10, z_roof + 0.15), (15.50, z_roof + 0.15),
    ]
    # Right cheek with 0.50mm 45-deg inner bottom lead-in chamfer
    right_prof = [
        (28.40, z_bot), (29.50, z_bot), (29.50, z_roof + 0.15),
        (27.90, z_roof + 0.15), (27.90, z_ch),
    ]
    # Extrude XZ polygons cleanly along Y via cross-section + rotateX(90)
    def extrude_xz(pts_xz, ya, yb):
        cs = m3d.CrossSection([pts_xz])
        # extrude along +Z (0..yb-ya) -> rotateX(+90) maps (x, y_2d, z_ext) -> (x, -z_ext, y_2d), so translate Y to yb!
        return m3d.Manifold.extrude(cs, yb - ya).rotate([90.0, 0.0, 0.0]).translate([0.0, yb, 0.0])

    return top + roof + extrude_xz(left_prof, y0, y1) + extrude_xz(right_prof, y0, y1)


def _load_engrave_font(font_path=None):
    """Load a bold TTF/OTF/TTC font (defaults to system Noto Sans CJK SC Bold for full Chinese + Latin support)."""
    from fontTools.ttLib import TTCollection, TTFont
    candidates = [font_path] if font_path else [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for fp in candidates:
        if not fp or not os.path.isfile(fp):
            continue
        if fp.lower().endswith(".ttc"):
            ttc = TTCollection(fp)
            for f in ttc.fonts:
                nm = f["name"].getDebugName(4) or ""
                if "SC" in nm or "Zen Hei" in nm:
                    return f
            return ttc.fonts[0]
        return TTFont(fp)
    raise FileNotFoundError("No bold TTF/OTF/TTC font found; pass --engrave-font /path/to/font.ttf")


def _text_to_cross_section(text, cap_height_mm, font_path=None, curve_steps=8):
    """Convert any UTF-8 string (Chinese + English + digits) into a clean 2D manifold3d.CrossSection."""
    from fontTools.pens.recordingPen import RecordingPen
    font = _load_engrave_font(font_path)
    upm = float(font["head"].unitsPerEm)
    cmap = font.getBestCmap()
    gset = font.getGlyphSet()
    hmtx = font["hmtx"].metrics
    scale = cap_height_mm / (upm * 0.72)

    def eval_quad(p0, p1, p2, n):
        pts = []
        for i in range(1, n + 1):
            t = i / n
            u = 1.0 - t
            pts.append((u*u*p0[0] + 2*u*t*p1[0] + t*t*p2[0], u*u*p0[1] + 2*u*t*p1[1] + t*t*p2[1]))
        return pts

    def eval_cubic(p0, p1, p2, p3, n):
        pts = []
        for i in range(1, n + 1):
            t = i / n
            u = 1.0 - t
            pts.append((
                u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0],
                u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1],
            ))
        return pts

    cs_all = None
    pen_x = 0.0
    for ch in text:
        gname = cmap.get(ord(ch))
        if not gname:
            pen_x += upm * 0.45 * scale
            continue
        adv = hmtx.get(gname, (upm * 0.5, 0))[0]
        rec = RecordingPen()
        gset[gname].draw(rec)
        contours = []
        cur = []
        pt = (0.0, 0.0)
        start_pt = (0.0, 0.0)
        for op, args in rec.value:
            if op == "moveTo":
                if len(cur) >= 3:
                    contours.append(cur)
                pt = args[0]
                start_pt = pt
                cur = [(pen_x + pt[0] * scale, pt[1] * scale)]
            elif op == "lineTo":
                pt = args[0]
                cur.append((pen_x + pt[0] * scale, pt[1] * scale))
            elif op == "qCurveTo":
                pts_q = list(args)
                if pts_q[-1] is None:
                    pts_q[-1] = start_pt
                for i in range(len(pts_q) - 1):
                    c1 = pts_q[i]
                    c2 = pts_q[i + 1] if i == len(pts_q) - 2 else (
                        0.5 * (pts_q[i][0] + pts_q[i + 1][0]),
                        0.5 * (pts_q[i][1] + pts_q[i + 1][1]),
                    )
                    for qx, qy in eval_quad(pt, c1, c2, curve_steps):
                        cur.append((pen_x + qx * scale, qy * scale))
                    pt = c2
            elif op == "curveTo":
                for cx, cy in eval_cubic(pt, args[0], args[1], args[2], curve_steps):
                    cur.append((pen_x + cx * scale, cy * scale))
                pt = args[2]
            elif op in ("closePath", "endPath"):
                if len(cur) >= 3:
                    contours.append(cur)
                cur = []
        if len(cur) >= 3:
            contours.append(cur)
        if contours:
            # Normalize winding: manifold3d uses Positive rule (CCW = solid, CW = hole).
            # OpenType CFF is already CCW outer; TrueType is CW outer -> flip if largest contour has negative area!
            def _signed_area(poly):
                return 0.5 * sum(poly[i][0]*poly[(i+1)%len(poly)][1] - poly[(i+1)%len(poly)][0]*poly[i][1] for i in range(len(poly)))
            largest = max(contours, key=lambda p: abs(_signed_area(p)))
            if _signed_area(largest) < 0:
                contours = [list(reversed(p)) for p in contours]
            g_cs = m3d.CrossSection(contours)
            cs_all = g_cs if cs_all is None else (cs_all + g_cs)
        pen_x += adv * scale
    return cs_all


# Exact 2.0mm-margin safe Textured-PEI engraving zones (100% synced with web/src/data/engraveZones.ts!)
# Surface-local (u=right, v=up): (X, Y) for palmrest & compact; (X, -v_lid) for 16.5-deg palm_slope_lid!
ENGRAVE_SAFE_ZONES = {
    "palmrest": {
        "palm":    (-3.5, 137.0, -109.5, -52.5, (1.0, 0.0), (4.5, 4.0), 0.0),
        "deck_bl": (-3.5,  76.5,  -52.5, -33.0, (0.5, 0.5), (2.0, 1.5), 0.0),
    },
    "minislope": {
        "slope":   (-3.5, 137.0,  -34.0,  -3.5, (1.0, 0.5), (5.5, 2.0), 0.0),
    },
    "compact": {
        "deck_bl": (-3.5,  76.5,  -52.0, -33.0, (0.5, 0.5), (2.5, 1.5), 0.0),
        "deck_tr": (114.0, 137.0, -24.0,  16.0, (0.5, 0.5), (1.5, 2.5), -90.0),
    },
}


def _place_engrave_cross_section(text, edition, zone_id=None, pos_x=None, pos_y=None, rot_deg=None, size_mm=None, font_path=None):
    """Build centered, rotated, zone-clamped 2D CrossSection in surface-local (u=right, v=up) coordinates."""
    text = (text or "").strip()
    if not text:
        return None
    has_cjk = any(ord(c) > 0x2E80 for c in text)
    if size_mm is None:
        size_mm = (8.5 if has_cjk else 7.0) if edition == "minislope" else (9.0 if has_cjk else 6.5)
    cs = _text_to_cross_section(text, size_mm, font_path=font_path)
    if cs is None or cs.is_empty():
        return None

    zones = ENGRAVE_SAFE_ZONES[edition]
    z_key = zone_id if zone_id in zones else next(iter(zones))
    u_min, u_max, v_min, v_max, (ax, ay), (ix, iy), def_rot = zones[z_key]
    angle = def_rot if rot_deg is None else float(rot_deg)

    x0, y0, x1, y1 = cs.bounds()
    raw_w, raw_h = x1 - x0, y1 - y0
    cs = cs.translate([-0.5 * (x0 + x1), -0.5 * (y0 + y1)])

    rad = math.radians(angle)
    rot_w = max(0.5, raw_w * abs(math.cos(rad)) + raw_h * abs(math.sin(rad)))
    rot_h = max(0.5, raw_w * abs(math.sin(rad)) + raw_h * abs(math.cos(rad)))
    s = min(1.0, (u_max - u_min) / rot_w, (v_max - v_min) / rot_h)
    if s < 0.9999:
        cs = cs.scale([s, s])
    if abs(angle) > 1e-3:
        cs = cs.rotate(angle)

    rx0, ry0, rx1, ry1 = cs.bounds()
    w, h = rx1 - rx0, ry1 - ry0
    rcx, rcy = 0.5 * (rx0 + rx1), 0.5 * (ry0 + ry1)

    zcx, zcy = 0.5 * (u_min + u_max), 0.5 * (v_min + v_max)
    min_x, max_x = min(zcx, u_min + 0.5 * w), max(zcx, u_max - 0.5 * w)
    min_y, max_y = min(zcy, v_min + 0.5 * h), max(zcy, v_max - 0.5 * h)

    if pos_x is None:
        lo_x, hi_x = min(zcx, min_x + ix), max(zcx, max_x - ix)
        cx = zcx if ax == 0.5 else (lo_x + ax * (hi_x - lo_x))
    else:
        cx = float(pos_x)
    if pos_y is None:
        lo_y, hi_y = min(zcy, min_y + iy), max(zcy, max_y - iy)
        cy = zcy if ay == 0.5 else (lo_y + ay * (hi_y - lo_y))
    else:
        cy = float(pos_y)

    cx = max(min_x, min(max_x, cx))
    cy = max(min_y, min(max_y, cy))
    return cs.translate([cx - rcx, cy - rcy])


def build_palm_engrave_solid(text, size_mm=None, depth_mm=0.40, font_path=None,
                             zone_id=None, pos_x=None, pos_y=None, rot_deg=None, edition="palmrest"):
    """
    Build recessed name-engraving cutter on horizontal flat PEI top covers (`palmrest` or `compact`).
    Supports custom zone, (pos_x, pos_y) center mm & CCW rot_deg, strictly clamped to 2.0mm safe zones (0-support!).
    """
    cs = _place_engrave_cross_section(
        text, edition, zone_id=zone_id, pos_x=pos_x, pos_y=pos_y, rot_deg=rot_deg, size_mm=size_mm, font_path=font_path
    )
    if cs is None:
        return None
    z0 = Z_TOP - depth_mm
    return m3d.Manifold.extrude(cs, Z_TOP + 0.20 - z0).translate([0.0, 0.0, z0])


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

    # 4x Hidden internal 41-deg dual-ramp snap-fit pockets carved POCKET_D (0.65mm) into 2.30mm wall (1.65mm solid exterior!)
    pz0, pz1, pz2, pz3 = POCKET_Z
    for x0, x1 in CLIP_FRONT_X:
        prof = [
            (in_y0 + 0.20, pz0),
            (in_y0 + 0.20, pz3),
            (in_y0,        pz3),
            (in_y0 - POCKET_D, pz2),
            (in_y0 - POCKET_D, pz1),
            (in_y0,        pz0),
        ]
        body = body - loft_xz_prism(x0 - 0.6, x1 + 0.6, prof)

    for x0, x1 in CLIP_BACK_X:
        prof = [
            (in_y1 - 0.20, pz0),
            (in_y1,        pz0),
            (in_y1 + POCKET_D, pz1),
            (in_y1 + POCKET_D, pz2),
            (in_y1,        pz3),
            (in_y1 - 0.20, pz3),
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
    body = _add_socket_anvils(body)
    body = _cut_foot_recesses(body, FEET_COMPACT)

    return export_manifold_stl(
        body,
        os.path.join(OUT_DIR, "case_bottom_0deg_fdm_flat.stl"),
        "In Falsus 6K+Esc v2 CNC Flush Bottom Case (0-Support FDM PETG/PLA)",
    )


# ===================== 2. SMOOTH 1.6MM SOLID PLA/PETG SWITCH PLATE =====================
PLATE_PILLARS = [
    # (cx, cy, radius_mm) — v2 mechanics-verified 6-pillar anti-tipping layout (all 6 keys inside hull, max 2kgf flex <= 0.52mm)
    (117.50,   8.00, 2.80),  # P1 Top-Right (between F and H5, >6.6mm clear of H5 & >7.6mm clear of F)
    (130.00, -41.00, 2.80),  # P2 Bottom-Right (right of Space stab, >4.1mm clear of stab & >16mm clear of H4)
    ( 21.43, -43.50, 2.80),  # P3 Bottom-Left (below LShift, >11mm clear of H2 & LShift)
    ( 38.00,  11.00, 2.50),  # P4 Top-Left of ASDF (above A, >2.8mm clear of RP2040 & >1.4mm clear of A)
    ( 71.44, -12.50, 2.50),  # P5 Mid-Center (between S/D & Space, cuts D 2kgf deflection from 1.37mm -> 0.24mm)
    (  1.35, -13.00, 2.50),  # P6 Left of LShift (pulls LShift +13.4mm strictly inside support convex hull)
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
            # Generous FDM-friendly 2u PCB stabilizer cutouts (100% compatible with clip-in & screw-in 1.6mm PCB stabs,
            # keeping continuous 1.12mm vertical switch-frame walls anchored solidly to the main plate!):
            # - Main housing + front wire-clip ears: 7.80mm wide (cx±8.20..16.00), down to cy-10.50mm
            # - Upper tall brass-nut/clip collar tab: 5.70mm wide (cx±9.10..14.80) up to cy+9.60mm
            plate = plate - box(cx - 16.00, cy - 10.50, -0.5, cx - 8.20, cy + 6.90, 2.2)
            plate = plate - box(cx + 8.20,  cy - 10.50, -0.5, cx + 16.00, cy + 6.90, 2.2)
            plate = plate - box(cx - 14.80, cy + 6.50,  -0.5, cx - 9.10, cy + 9.60, 2.2)
            plate = plate - box(cx + 9.10,  cy + 6.50,  -0.5, cx + 14.80, cy + 9.60, 2.2)

    # Merged top-left Esc (12x12x6mm + top cover OD 13.6mm Esc bezel sleeve) + RP2040-Zero top-open clearance bay
    # esc_bay bottom at -1.10 clears top cover Esc sleeve (y_min = 6.0 - 6.8 = -0.80) by 0.30mm;
    # rp_cut right at RP_X1 + 1.50 = 33.00 clears v2 extended F.Cu castellated SMD pads (x_max = 32.50) by 0.50mm!
    esc_bay = box(px0 - 2.0, -1.10, -0.5, 11.50, py1 + 2.0, 2.2)
    rp_cut = extrude_poly(rounded_rect_pts(11.20, RP_Y0 - 0.95, RP_X1 + 1.50, py1 + 2.0, 1.2, segs=8), -0.5, 2.2)
    plate = plate - esc_bay - rp_cut

    # 5x Circular M2 screwdriver/washer-head clearance holes (Ø6.2mm)
    for mx, my in MOUNT_HOLES:
        plate = plate - cyl(mx, my, -0.5, 2.2, 3.10, 3.10, segs=32)

    # 6x Underside leveling support pillars (Z = -3.35 .. 0.00mm, touching bare PCB solder mask!)
    for sx, sy, sr in PLATE_PILLARS:
        plate = plate + cyl(sx, sy, -PLATE_PILLAR_H, 0.20, sr, sr, segs=32)

    # Pre-flip 180 deg around X axis (y_mid = -18.00, z_top = 1.60) so flat plate top sits at Z=0 on PEI bed
    # and the 6 leveling pillars point straight UP -> 100% 0-SUPPORT FDM printing!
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
        "In Falsus 6K+Esc v2 1.6mm Plate + 6x 3.35mm Pillars (Pre-Flipped 0-Support)",
    )


# ===================== 3. CNC-STYLE FLUSH TOP CASE WITH HIDDEN CANTILEVER CLIPS =====================
def generate_top_cover(engrave_text="", engrave_size=None, engrave_depth=0.40, engrave_font=None,
                       engrave_zone=None, engrave_x=None, engrave_y=None, engrave_rot=None, out_path=None):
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

    # Build the 4 independent low-strain PLA/PETG spring arms (CLIP_T=1.15mm, L_eff=8.8mm, strain ~1.22% < PLA yield!)
    htip, h0, h1, h2, h3 = HOOK_Z
    for x0, x1 in CLIP_FRONT_X:
        # Arm body spans y in [ty0, ty0 + CLIP_T], hook protrudes -Y by CLIP_HOOK_OUT (0.75mm -> 0.55mm net engagement!)
        prof = [
            (ty0,                 Z_DECK_BOT + 0.1),
            (ty0,                 h3),
            (ty0 - CLIP_HOOK_OUT, h2),
            (ty0 - CLIP_HOOK_OUT, h1),
            (ty0,                 h0),
            (ty0,                 htip),
            (ty0 + CLIP_T,        htip),
            (ty0 + CLIP_T,        Z_DECK_BOT + 0.1),
        ]
        top = top + loft_xz_prism(x0, x1, prof)

    for x0, x1 in CLIP_BACK_X:
        # Arm body spans y in [ty1 - CLIP_T, ty1], hook protrudes +Y by CLIP_HOOK_OUT
        prof = [
            (ty1 - CLIP_T,        Z_DECK_BOT + 0.1),
            (ty1 - CLIP_T,        htip),
            (ty1,                 htip),
            (ty1,                 h0),
            (ty1 + CLIP_HOOK_OUT, h1),
            (ty1 + CLIP_HOOK_OUT, h2),
            (ty1,                 h3),
            (ty1,                 Z_DECK_BOT + 0.1),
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

    # ---- CIRCULAR RECESSED ESC FINGER WELL + INTEGRATED INNER BEZEL SLEEVE (0-SUPPORT!) ----
    # Sleeve descends from top deck (Z=15.50) down to Z=14.00 (OD Ø13.6mm / ID Ø10.4mm -> hides green PCB from all angles,
    # clears every 12x12x6mm switch housing <=13.60mm by >=0.40mm and plunger <=Ø7.5mm by >=1.45mm radially!).
    # Continuous 45-deg machined cone from Ø15.0mm (Z=17.50) down to Ø10.4mm (Z=15.20) guarantees 100% 0-support upside-down print!
    esc_sleeve = cyl(ESC_POS[0], ESC_POS[1], 14.00, Z_DECK_BOT + 0.40, 6.80, 6.80, segs=48)
    top = top + esc_sleeve
    esc_bore = cyl(ESC_POS[0], ESC_POS[1], 13.80, Z_TOP + 0.20, 5.20, 5.20, segs=48)
    esc_funnel = cyl(ESC_POS[0], ESC_POS[1], 15.20, Z_TOP + 0.20, 5.20, 7.70, segs=48)
    top = top - esc_bore - esc_funnel

    # ---- DUAL CIRCULAR BOOT & RESET PINHOLES + RECESSED 'B' & 'R' LABELS (0-SUPPORT!) ----
    top = _cut_boot_reset_features(top)

    # ---- INTERNAL USB-C ANTI-TORQUE SADDLE (10.8mm wide, Z_roof=14.55 -> clears flat & +0.7mm tilted PCB!) ----
    top = _add_usbc_cradle(top)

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

    # Optional custom name engraving on compact safe PEI zones (deck_bl 80x19mm or deck_tr 23x40mm, 0-support!)
    if engrave_text and engrave_text.strip():
        engr = build_palm_engrave_solid(
            engrave_text, size_mm=engrave_size, depth_mm=engrave_depth, font_path=engrave_font,
            zone_id=engrave_zone, pos_x=engrave_x, pos_y=engrave_y, rot_deg=engrave_rot, edition="compact",
        )
        if engr is not None:
            top = top - engr
            print(f"  Applied compact top-cover engraving: {engrave_text!r} (depth={engrave_depth:.2f}mm)")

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
        out_path or os.path.join(OUT_DIR, "top_cover_pla.stl"),
        "In Falsus 6K+Esc v2 CNC Flush Top Case (Pre-Flipped Face-Down 0-Support)",
    )


# ===================== 4 & 5. 0-DEG MONOLITHIC PALM-REST EDITION (3-PART 0-SUPPORT) =====================
PALM_Y0 = -115.00                # extends 57.5mm forward from keyboard waist Y=-57.50 (total 148.5 x 135.0 mm)
PALM_FLOOR_Z = 2.45              # 2.45mm solid vault floor (leaves 1.45mm over front foot pockets!) -> 12.65mm open flat vault!
PALM_VAULT_CEIL_Z = 15.10        # underside of palm deck (2.40mm solid top deck -> zero wrist flex!)
PALM_BULK_Y0, PALM_BULK_Y1 = -57.85, -55.20  # 2.65mm solid internal bulkhead isolating coins from PCB!

# 6x Balanced hidden perimeter cantilever snap clips for Monolithic Palm-Rest Top Cover:
#   - 2 Rear (CLIP_BACK_X = [50..66], [96..112])
#   - 2 Side (Left/Right waist beside palm vault)
#   - 2 Front (straddling front-center pry groove [59..75])
PALM_SIDE_CLIP_Y  = (-86.0, -70.0)
PALM_FRONT_CLIP_X = [(22.0, 38.0), (96.0, 112.0)]
PALM_PRY_X0, PALM_PRY_X1 = 59.0, 75.0  # hidden front-center fingernail pry groove


def generate_bottom_palmrest():
    """
    Monolithic CNC Bottom Chassis with Integrated 0-deg Palm Rest & Giant Open Counterweight Vault!
      - Footprint: 148.50 x 135.00 x 11.50 mm (single continuous seamless perimeter!)
      - Rear PCB bay: 100% identical mounting geometry (shares PCB & 6-pillar plate_1.6mm_pla.stl!)
      - Solid 2.65mm internal bulkhead isolates PCB completely from Front Counterweight Vault
      - Front Counterweight Vault: 140.7 x 53.2 x 12.9 mm uniform flat open bay (84-98x 1-jiao coins = 269-314g!)
      - 6x Balanced hidden 40-deg perimeter snap pockets (2 Rear + 2 Side + 2 Front) -> 100% 0-support upright!
    """
    in_x0 = OUT_X0 + WALL_OUT     # -5.20
    in_x1 = OUT_X1 - WALL_OUT     # 138.70
    in_y1 = OUT_Y1 - WALL_OUT     # 17.70
    in_y0_palm = PALM_Y0 + WALL_OUT  # -112.70
    in_r = OUT_R - WALL_OUT       # 2.20

    # 1. Single continuous monolithic outer shell (148.5 x 135.0 x 11.5mm, R4.5 corners, 0.6mm base + 0.5mm waist chamfer)
    outer_layers = [
        (0.00,           OUT_X0 + 0.60, PALM_Y0 + 0.60, OUT_X1 - 0.60, OUT_Y1 - 0.60, OUT_R - 0.60),
        (0.60,           OUT_X0,        PALM_Y0,        OUT_X1,        OUT_Y1,        OUT_R),
        (Z_SPLIT - 0.50, OUT_X0,        PALM_Y0,        OUT_X1,        OUT_Y1,        OUT_R),
        (Z_SPLIT,        OUT_X0 + 0.50, PALM_Y0 + 0.50, OUT_X1 - 0.50, OUT_Y1 - 0.50, OUT_R - 0.50),
    ]
    body = loft_rounded_rect_layers(outer_layers, segs=14)

    # 2. Carve Rear PCB Cavity (Y: PALM_BULK_Y1(-55.20) .. in_y1(17.70), floor Z = Z_FLOOR(3.30))
    pcb_cav = extrude_poly(
        rounded_rect_pts_2r(in_x0, PALM_BULK_Y1, in_x1, in_y1, 1.0, in_r, segs=12),
        Z_FLOOR, Z_SPLIT + 1.0
    )
    # 3. Carve Giant Open Flat Front Counterweight Vault (Y: -112.70 .. PALM_BULK_Y0(-57.85), floor Z = 2.20)
    vault_cav = extrude_poly(
        rounded_rect_pts_2r(in_x0, in_y0_palm, in_x1, PALM_BULK_Y0, in_r, 1.0, segs=12),
        PALM_FLOOR_Z, Z_SPLIT + 1.0
    )
    body = body - pcb_cav - vault_cav

    # 4. 5x Circular gusseted M2x6 bosses (identical to compact bottom case!)
    for mx, my in MOUNT_HOLES:
        body = body + cyl(mx, my, Z_FLOOR - 0.2, Z_PCB_BOT, 3.10, 3.10, segs=36)
        body = body + cyl(mx, my, Z_FLOOR - 0.2, Z_FLOOR + 1.30, 3.90, 3.10, segs=36)
    for mx, my in MOUNT_HOLES:
        body = body - cyl(mx, my, 2.60, Z_PCB_BOT + 0.1, 0.825, 0.825, segs=32)
        body = body - cyl(mx, my, Z_PCB_BOT - 0.45, Z_PCB_BOT + 0.1, 0.825, 1.30, segs=32)

    # 5. 6x Hidden 41-deg internal snap pockets around full perimeter (POCKET_D=0.65mm -> 1.65mm solid exterior, 0-support!)
    pz0, pz1, pz2, pz3 = POCKET_Z
    # 2 Rear pockets (Y = in_y1 = +17.70)
    for x0, x1 in CLIP_BACK_X:
        prof = [
            (in_y1 - 0.20, pz0), (in_y1, pz0),
            (in_y1 + POCKET_D, pz1), (in_y1 + POCKET_D, pz2),
            (in_y1, pz3), (in_y1 - 0.20, pz3),
        ]
        body = body - loft_xz_prism(x0 - 0.6, x1 + 0.6, prof)

    # 2 Front pockets (Y = in_y0_palm = -112.70)
    for x0, x1 in PALM_FRONT_CLIP_X:
        prof = [
            (in_y0_palm + 0.20, pz0), (in_y0_palm + 0.20, pz3), (in_y0_palm, pz3),
            (in_y0_palm - POCKET_D, pz2), (in_y0_palm - POCKET_D, pz1), (in_y0_palm, pz0),
        ]
        body = body - loft_xz_prism(x0 - 0.6, x1 + 0.6, prof)

    # 2 Side pockets on Left (in_x0 = -5.20) & Right (in_x1 = 138.70) inner walls
    sy0, sy1 = PALM_SIDE_CLIP_Y
    prof_l = [
        (in_x0 + 0.20, pz0), (in_x0 + 0.20, pz3), (in_x0, pz3),
        (in_x0 - POCKET_D, pz2), (in_x0 - POCKET_D, pz1), (in_x0, pz0),
    ]
    prof_r = [
        (in_x1 - 0.20, pz0), (in_x1, pz0),
        (in_x1 + POCKET_D, pz1), (in_x1 + POCKET_D, pz2),
        (in_x1, pz3), (in_x1 - 0.20, pz3),
    ]
    body = body - loft_yz_prism(sy0 - 0.6, sy1 + 0.6, prof_l)
    body = body - loft_yz_prism(sy0 - 0.6, sy1 + 0.6, prof_r)

    # 6. Rear USB-C open-top U-slot + Left/Right/Front-Center fingernail pry grooves (all 0-support!)
    body = body - box(USBC_X0, in_y1 - 0.5, USBC_Z0, USBC_X1, OUT_Y1 + 1.0, Z_SPLIT + 1.0)
    pry_l = loft_rounded_rect_layers([
        (Z_SPLIT - 0.70, OUT_X0 - 0.5, PRY_Y0 + 0.7, OUT_X0 + 0.1, PRY_Y1 - 0.7, 0.2),
        (Z_SPLIT + 0.20, OUT_X0 - 0.5, PRY_Y0,       OUT_X0 + 1.0, PRY_Y1,       0.2),
    ], segs=4)
    pry_r = loft_rounded_rect_layers([
        (Z_SPLIT - 0.70, OUT_X1 - 0.1, PRY_Y0 + 0.7, OUT_X1 + 0.5, PRY_Y1 - 0.7, 0.2),
        (Z_SPLIT + 0.20, OUT_X1 - 1.0, PRY_Y0,       OUT_X1 + 0.5, PRY_Y1,       0.2),
    ], segs=4)
    pry_f = loft_rounded_rect_layers([
        (Z_SPLIT - 0.70, PALM_PRY_X0 + 0.7, PALM_Y0 - 0.5, PALM_PRY_X1 - 0.7, PALM_Y0 + 0.1, 0.2),
        (Z_SPLIT + 0.20, PALM_PRY_X0,       PALM_Y0 - 0.5, PALM_PRY_X1,       PALM_Y0 + 1.0, 0.2),
    ], segs=4)
    body = body - pry_l - pry_r - pry_f
    body = _add_socket_anvils(body)
    body = _cut_foot_recesses(body, FEET_PALM)

    return export_manifold_stl(
        body,
        os.path.join(OUT_DIR, "case_bottom_palmrest.stl"),
        "In Falsus 6K+Esc v2 Monolithic Palm-Rest Bottom Case + Open Vault (0-Support)",
    )


def generate_top_cover_palmrest(engrave_text="", engrave_size=None, engrave_depth=0.40, engrave_font=None,
                                engrave_zone=None, engrave_x=None, engrave_y=None, engrave_rot=None, out_path=None):
    """
    Monolithic Seamless 0-deg Flush Top Cover (`top_cover_palmrest.stl`), pre-flipped FLAT FACE-DOWN on PEI bed!
      - 148.50 x 135.00 mm SINGLE ZERO-SEAM top surface from keyboard rear to palm rest front bevel!
      - 100% 0-support upside-down printing (flat top @ Z_print=0.0, 45-deg keycap/Esc/perimeter chamfers,
        upward-opening hollowed counterweight ceiling @ Z_print=2.40mm, 6x 40-deg cantilever clips!)
      - Integrated 2.2mm stiffening & coin-sealing cross-rib directly above bottom bulkhead (0.30mm gap -> zero coin escape!)
      - Integrated OD Ø13.6 / ID Ø10.4 Esc inner bezel sleeve (hides green PCB, 0 supports!)
      - Optional 0.40mm recessed custom name engraving (Chinese + English + digits) on palm-rest bottom-right corner
    """
    in_x0 = OUT_X0 + WALL_OUT         # -5.20
    in_x1 = OUT_X1 - WALL_OUT         # 138.70
    in_y1 = OUT_Y1 - WALL_OUT         # 17.70
    in_y0_palm = PALM_Y0 + WALL_OUT   # -112.70
    in_r = OUT_R - WALL_OUT           # 2.20

    # 1. Monolithic outer shell (Z = 11.50 .. 17.50) with continuous waist chamfer & smooth curved front palm bevel!
    outer_layers = [
        (Z_SPLIT,        OUT_X0 + 0.50, PALM_Y0 + 0.50, OUT_X1 - 0.50, OUT_Y1 - 0.50, OUT_R - 0.50),
        (Z_SPLIT + 0.50, OUT_X0,        PALM_Y0,        OUT_X1,        OUT_Y1,        OUT_R),
        (12.10,          OUT_X0,        PALM_Y0,        OUT_X1,        OUT_Y1,        OUT_R),
        # Smooth convex anti-digging front palm bevel (10 -> 22 -> 36 -> 42 deg, 0 supports!)
        (13.50,          OUT_X0,        PALM_Y0 + 0.25, OUT_X1,        OUT_Y1,        OUT_R),
        (14.95,          OUT_X0,        PALM_Y0 + 0.85, OUT_X1,        OUT_Y1,        OUT_R),
        (16.30,          OUT_X0,        PALM_Y0 + 1.85, OUT_X1,        OUT_Y1,        OUT_R),
        (16.50,          OUT_X0,        PALM_Y0 + 2.00, OUT_X1,        OUT_Y1,        OUT_R),
        # Top CNC 0.90mm x 42-deg continuous perimeter chamfer
        (Z_TOP,          OUT_X0 + 0.90, PALM_Y0 + 2.90, OUT_X1 - 0.90, OUT_Y1 - 0.90, OUT_R - 0.90),
    ]
    top = loft_rounded_rect_layers(outer_layers, segs=14)

    # 2. Hollow interior into Rear Keyboard Bay (ceiling Z=15.50) + Front Vault Bay (ceiling Z=15.10),
    #    naturally leaving a solid 2.20mm structural & coin-sealing cross-rib at Y = -57.60..-55.40 (Z = 11.80..17.50)!
    rib_y0, rib_y1 = -57.60, -55.40
    rear_cav = extrude_poly(
        rounded_rect_pts_2r(in_x0, rib_y1, in_x1, in_y1, 0.8, in_r, segs=12),
        Z_SPLIT - 0.20, Z_DECK_BOT
    )
    front_cav = loft_rounded_rect_layers_2r([
        (Z_SPLIT - 0.20,    in_x0, in_y0_palm,        in_x1, rib_y0, in_r, 0.8),
        (13.50,             in_x0, in_y0_palm,        in_x1, rib_y0, in_r, 0.8),
        (PALM_VAULT_CEIL_Z, in_x0, in_y0_palm + 1.50, in_x1, rib_y0, in_r, 0.8),
    ], segs=12)
    # 0.30mm vertical clearance between bottom bulkhead top (Z=11.50) and top sealing rib bottom (Z=11.80)
    rib_clear = box(in_x0, rib_y0 - 0.4, Z_SPLIT - 0.20, in_x1, rib_y1 + 0.4, Z_SPLIT + 0.30)
    top = top - rear_cav - front_cav - rib_clear

    # 3. Continuous Perimeter Alignment Tongue + 6x Independent PETG Cantilever Snap Clips
    SLIP = 0.20
    TONGUE_T = 1.40
    tx0, tx1 = in_x0 + SLIP, in_x1 - SLIP                   # -5.00 .. 138.50
    ty0, ty1 = in_y0_palm + SLIP, in_y1 - SLIP              # -112.50 .. 17.50
    tr_out = max(0.8, in_r - SLIP)
    ix0, ix1 = tx0 + TONGUE_T, tx1 - TONGUE_T               # -3.60 .. 137.10
    iy0, iy1 = ty0 + TONGUE_T, ty1 - TONGUE_T               # -111.10 .. 16.10
    tr_in = max(0.5, tr_out - TONGUE_T)

    # Alignment tongue ring (Z = 9.30 .. 15.20, stopping at PALM_VAULT_CEIL_Z+0.1 in front and joining Z_DECK_BOT in rear)
    # Notch out the bulkhead zone (Y = -58.10..-54.90) below Z=11.80 so tongue never collides with bottom bulkhead!
    tongue_out = extrude_poly(rounded_rect_pts(tx0, ty0, tx1, ty1, tr_out, segs=12), 9.30, Z_DECK_BOT + 0.1)
    tongue_in  = extrude_poly(rounded_rect_pts(ix0, iy0, ix1, iy1, tr_in,  segs=12), 9.10, Z_DECK_BOT + 0.3)
    tongue = tongue_out - tongue_in
    # Trim tongue at bottom bulkhead ends so it clears the bulkhead (Y = -57.85..-55.20, Z <= 11.50) by >= 0.30mm!
    tongue = tongue - box(OUT_X0, PALM_BULK_Y0 - 0.40, 9.0, OUT_X1, PALM_BULK_Y1 + 0.40, Z_SPLIT + 0.30)

    # Cut 1.6mm isolation relief slots around all 6 cantilever clips + rear USB-C bay
    for x0, x1 in CLIP_BACK_X:
        tongue = tongue - box(x0 - 1.6, iy1 - 0.5, 9.0, x1 + 1.6, ty1 + 0.5, Z_DECK_BOT - 0.1)
    for x0, x1 in PALM_FRONT_CLIP_X:
        tongue = tongue - box(x0 - 1.6, ty0 - 0.5, 9.0, x1 + 1.6, iy0 + 0.5, PALM_VAULT_CEIL_Z - 0.1)
    sy0, sy1 = PALM_SIDE_CLIP_Y
    tongue = tongue - box(tx0 - 0.5, sy0 - 1.6, 9.0, ix0 + 0.5, sy1 + 1.6, PALM_VAULT_CEIL_Z - 0.1)
    tongue = tongue - box(ix1 - 0.5, sy0 - 1.6, 9.0, tx1 + 0.5, sy1 + 1.6, PALM_VAULT_CEIL_Z - 0.1)
    tongue = tongue - box(USBC_X0 - 1.0, iy1 - 0.5, 9.0, USBC_X1 + 1.0, OUT_Y1 + 1.0, Z_DECK_BOT + 0.2)
    top = top + tongue

    # 6x Independent Low-Strain PLA/PETG Cantilever Spring Arms (CLIP_T=1.15mm, L_eff=8.4~8.8mm, 0.55mm net click!)
    htip, h0, h1, h2, h3 = HOOK_Z
    for x0, x1 in CLIP_BACK_X:
        prof = [
            (ty1 - CLIP_T, Z_DECK_BOT + 0.1), (ty1 - CLIP_T, htip), (ty1, htip), (ty1, h0),
            (ty1 + CLIP_HOOK_OUT, h1), (ty1 + CLIP_HOOK_OUT, h2), (ty1, h3), (ty1, Z_DECK_BOT + 0.1),
        ]
        top = top + loft_xz_prism(x0, x1, prof)

    for x0, x1 in PALM_FRONT_CLIP_X:
        prof = [
            (ty0, PALM_VAULT_CEIL_Z + 0.2), (ty0, h3),
            (ty0 - CLIP_HOOK_OUT, h2), (ty0 - CLIP_HOOK_OUT, h1),
            (ty0, h0), (ty0, htip), (ty0 + CLIP_T, htip), (ty0 + CLIP_T, PALM_VAULT_CEIL_Z + 0.2),
        ]
        top = top + loft_xz_prism(x0, x1, prof)

    prof_l = [
        (tx0, PALM_VAULT_CEIL_Z + 0.2), (tx0, h3),
        (tx0 - CLIP_HOOK_OUT, h2), (tx0 - CLIP_HOOK_OUT, h1),
        (tx0, h0), (tx0, htip), (tx0 + CLIP_T, htip), (tx0 + CLIP_T, PALM_VAULT_CEIL_Z + 0.2),
    ]
    prof_r = [
        (tx1 - CLIP_T, PALM_VAULT_CEIL_Z + 0.2), (tx1 - CLIP_T, htip), (tx1, htip), (tx1, h0),
        (tx1 + CLIP_HOOK_OUT, h1), (tx1 + CLIP_HOOK_OUT, h2), (tx1, h3), (tx1, PALM_VAULT_CEIL_Z + 0.2),
    ]
    top = top + loft_yz_prism(sy0, sy1, prof_l) + loft_yz_prism(sy0, sy1, prof_r)

    # 4. Chamfered Keycap Windows (identical to compact top cover!)
    def chamfered_window(x0, y0, x1, y1, r=1.80, ch=1.00):
        return loft_rounded_rect_layers([
            (Z_DECK_BOT - 0.5, x0, y0, x1, y1, r),
            (Z_TOP - ch,       x0, y0, x1, y1, r),
            (Z_TOP + 0.2,      x0 - ch - 0.2, y0 - ch - 0.2, x1 + ch + 0.2, y1 + ch + 0.2, r + ch + 0.2),
        ], segs=10)

    top = top - chamfered_window(32.30, -10.50, 110.60, 10.60, r=1.80, ch=1.00)
    top = top - chamfered_window(-1.10, -29.65,  43.95, -8.50, r=1.80, ch=1.00)
    top = top - chamfered_window(32.30, -11.00,  43.95, -8.00, r=0.80, ch=1.00)
    top = top - chamfered_window(79.90, -48.70, 134.45, -27.50, r=2.00, ch=1.00)

    # 5. Recessed Esc Finger Well + Integrated Inner Bezel Sleeve (OD Ø13.6 / ID Ø10.4, 0-support!)
    esc_sleeve = cyl(ESC_POS[0], ESC_POS[1], 14.00, Z_DECK_BOT + 0.40, 6.80, 6.80, segs=48)
    top = top + esc_sleeve
    esc_bore = cyl(ESC_POS[0], ESC_POS[1], 13.80, Z_TOP + 0.20, 5.20, 5.20, segs=48)
    esc_funnel = cyl(ESC_POS[0], ESC_POS[1], 15.20, Z_TOP + 0.20, 5.20, 7.70, segs=48)
    top = top - esc_bore - esc_funnel

    # 6. Dual Circular BOOT & RESET Pinholes + Recessed 'B' & 'R' Labels (0-support!)
    top = _cut_boot_reset_features(top)

    # 6b. Internal USB-C Anti-Torque Saddle (10.8mm wide, Z_roof=14.55 -> clears flat & +0.7mm tilted PCB!)
    top = _add_usbc_cradle(top)

    # 7. Rear USB-C Recessed Port Bay + Matching Left/Right/Front-Center Pry Grooves
    top = top - box(USBC_X0, in_y1, Z_SPLIT - 0.5, USBC_X1, OUT_Y1 + 1.0, Z_TOP + 0.5)
    pry_l = loft_rounded_rect_layers([
        (Z_SPLIT - 0.20, OUT_X0 - 0.5, PRY_Y0,       OUT_X0 + 1.0, PRY_Y1,       0.2),
        (Z_SPLIT + 0.70, OUT_X0 - 0.5, PRY_Y0 + 0.7, OUT_X0 + 0.1, PRY_Y1 - 0.7, 0.2),
    ], segs=4)
    pry_r = loft_rounded_rect_layers([
        (Z_SPLIT - 0.20, OUT_X1 - 1.0, PRY_Y0,       OUT_X1 + 0.5, PRY_Y1,       0.2),
        (Z_SPLIT + 0.70, OUT_X1 - 0.1, PRY_Y0 + 0.7, OUT_X1 + 0.5, PRY_Y1 - 0.7, 0.2),
    ], segs=4)
    pry_f = loft_rounded_rect_layers([
        (Z_SPLIT - 0.20, PALM_PRY_X0,       PALM_Y0 - 0.5, PALM_PRY_X1,       PALM_Y0 + 1.0, 0.2),
        (Z_SPLIT + 0.70, PALM_PRY_X0 + 0.7, PALM_Y0 - 0.5, PALM_PRY_X1 - 0.7, PALM_Y0 + 0.1, 0.2),
    ], segs=4)
    top = top - pry_l - pry_r - pry_f

    # 7b. Optional Custom Name Engraving on Palm-Rest Flat PEI Zones (0-support upside-down!)
    if engrave_text and engrave_text.strip():
        engr = build_palm_engrave_solid(
            engrave_text, size_mm=engrave_size, depth_mm=engrave_depth, font_path=engrave_font,
            zone_id=engrave_zone, pos_x=engrave_x, pos_y=engrave_y, rot_deg=engrave_rot, edition="palmrest",
        )
        if engr is not None:
            top = top - engr
            print(f"  Applied palm-rest engraving: {engrave_text!r} (depth={engrave_depth:.2f}mm)")

    # 8. Pre-flip 180 deg around X axis so seamless top surface (Z=17.50) sits flat at Z_print=0.0 on PEI bed!
    # Inverse in 3D viewer: y_world = 2*Y_MID - y_stl (Y_MID = -47.50 -> -95.00 - y_stl), z_world = 17.50 - z_stl
    y_mid = 0.5 * (PALM_Y0 + OUT_Y1)  # -47.50
    flip_mat = np.array([
        [1.0,  0.0,  0.0, 0.0],
        [0.0, -1.0,  0.0, 2.0 * y_mid],
        [0.0,  0.0, -1.0, Z_TOP],
    ], dtype=np.float64)
    top_print = top.transform(flip_mat)

    return export_manifold_stl(
        top_print,
        out_path or os.path.join(OUT_DIR, "top_cover_palmrest.stl"),
        "In Falsus 6K+Esc v2 Monolithic Seamless Palm-Rest Top Cover (0-Support)",
    )


# ===================== 6, 7 & 8. 16.5-DEG DUAL-PEI SNAP-ON MINI-SLOPE EDITION (4-PART 1-PLATE 0-SUPPORT) =====================
# Ergonomically tailored for resting the lower 1/4 of the palm on the keyboard edge while fingers sit on ASDF+Space:
#   - 16.5-deg gentle ergonomic palm slope (tan 16.5° = 0.296 < skin-PETG friction μ -> zero slip, halves wrist extension!)
#   - BOTH big visual/touch surfaces (`top_cover_mini_slope.stl` AND `palm_slope_lid.stl`) print 100% FLAT FACE-DOWN on Textured PEI!
#   - Flush straight side walls (X=-7.50..141.00) with zero corner shelf & unbroken 1.0mm CNC V-groove waist (Z=11.50 -> 13.93°)
#   - Symmetrical twin 3-stage rounded convex shadow groove between top cover & palm lid: 0.000mm^3 independent zero-scratch removal!
#   - Optional hidden mini counterweight vault under palm_slope_lid + front silicone feet directly under slope (zero tipping!)
MINI_THETA_DEG   = 16.5
MINI_THETA_RAD   = math.radians(MINI_THETA_DEG)
MINI_CA, MINI_SA = math.cos(MINI_THETA_RAD), math.sin(MINI_THETA_RAD)
MINI_Y_NOSE      = -94.60                          # total depth 148.50 x 114.60 x 17.50 mm (-20.4mm shorter than full palmrest!)
MINI_Y_CREST     = -58.00                          # palm lid rear wall strictly <= -58.00 (0.50mm clear of top cover -57.50!)
MINI_Z_CREST     = 16.75                           # PEI flat edge starts at (-59.17, 16.40) -> tangent to top cover (-55.52, 17.50)!
MINI_SLANT       = 38.05                           # full lid slant length along 16.5-deg plane (35.33mm uninterrupted flat PEI!)
MINI_WAIST_Z1    = 2.30                            # front waist Z at Y_NOSE (unbroken 13.93° CNC V-groove from (Y=-57.50, Z=11.50)!)
MINI_WAIST_RAD   = math.atan2(Z_SPLIT - MINI_WAIST_Z1, OUT_Y0 - MINI_Y_NOSE)
MINI_W_CA, MINI_W_SA = math.cos(MINI_WAIST_RAD), math.sin(MINI_WAIST_RAD)
MINI_WAIST_S_NOSE = math.hypot(OUT_Y0 - MINI_Y_NOSE, Z_SPLIT - MINI_WAIST_Z1)  # 38.22 mm
MINI_CLIP_V0, MINI_CLIP_V1 = 9.0, 21.0             # 12mm wide low-strain left/right cantilever snap clips for palm_slope_lid
MINI_PRY_X0, MINI_PRY_X1   = 58.5, 75.0            # hidden 16.5-18mm front-center fingernail pry cove (zero metal tools!)

# Right-handed rigid transform (det = +1): palm_slope_lid PEI print coords (u=X, v=down-slope, w=up from PEI bed) -> World (X, Y, Z)
# Equivalent elementary transform in Three.js/WASM: rotateX(180 + 16.5 deg) then translate(0, MINI_Y_CREST, MINI_Z_CREST)!
M_MINI_LID_TO_WORLD = np.array([
    [1.0,  0.0,      0.0,       0.0],
    [0.0, -MINI_CA,  MINI_SA,   MINI_Y_CREST],
    [0.0, -MINI_SA, -MINI_CA,   MINI_Z_CREST],
], dtype=np.float64)
M_WORLD_TO_MINI_LID = np.linalg.inv(np.vstack([M_MINI_LID_TO_WORLD, [0.0, 0.0, 0.0, 1.0]]))[:3, :]

# Continuous unbroken side waist frame: origin at (0, OUT_Y0=-57.50, Z_SPLIT=11.50), +s toward front nose, +n normal UP
M_MINI_WAIST_TO_WORLD = np.array([
    [1.0,  0.0,       0.0,        0.0],
    [0.0, -MINI_W_CA, -MINI_W_SA, OUT_Y0],
    [0.0, -MINI_W_SA,  MINI_W_CA, Z_SPLIT],
], dtype=np.float64)

# Front 3 silicone feet sit directly beneath the 16.5-deg front palm slope (Y=-83.0 -> contact edge -90.15, >27mm clear of H3, ZERO tipping!)
FEET_MINI_SLOPE = [
    (  6.00,   9.00), ( 66.75,   9.00), (116.00,   9.00),
    ( 16.00, -83.00), ( 66.75, -83.00), (117.50, -83.00),
]


def build_minislope_engrave_solid(text, size_mm=None, depth_mm=0.40, font_path=None,
                                  zone_id=None, pos_x=None, pos_y=None, rot_deg=None):
    """
    Build recessed name-engraving cutter in `palm_slope_lid.stl` PEI PRINT coordinates (w = 0..depth_mm -> 0-deg overhang!).
    Supports custom (pos_x, pos_y) in surface-local (u=right, v=-v_lid up) & CCW rot_deg, strictly clamped to 2.0mm safe zone.
    """
    cs = _place_engrave_cross_section(
        text, "minislope", zone_id=zone_id, pos_x=pos_x, pos_y=pos_y, rot_deg=rot_deg, size_mm=size_mm, font_path=font_path
    )
    if cs is None:
        return None
    cutter = m3d.Manifold.extrude(cs, depth_mm + 0.25).translate([0.0, 0.0, -depth_mm])
    return cutter.rotate([180.0, 0.0, 0.0])


def generate_bottom_mini_slope():
    """
    3rd Edition — Seamless-Side 16.5-deg Sloped Bottom Chassis (`case_bottom_mini_slope.stl`, upright 0-support!):
      - Footprint: 148.50 x 114.60 x 11.50 mm (straight flush side walls, unbroken Z=11.50 -> 13.93° CNC waist V-groove)
      - Rear PCB bay: 100% shared mounting geometry (5x M2x6 bosses, 6x Kailh anvils, 4x clip pockets, USB-C bay, side pry grooves)
      - Front mini counterweight vault (Z_floor=2.45mm, 45° self-centering inner rim chamfer, 2x 41° side snap pockets)
      - Front-center hidden 45° fingernail pry cove (zero metal tools!) + 6x Ø15.6x1.0mm foot pockets (front row at Y=-83.0 -> 0 tipping!)
    """
    in_x0 = OUT_X0 + WALL_OUT     # -5.20
    in_x1 = OUT_X1 - WALL_OUT     # 138.70
    in_y0 = OUT_Y0 + WALL_OUT     # -55.20
    in_y1 = OUT_Y1 - WALL_OUT     # 17.70
    in_r  = OUT_R - WALL_OUT      # 2.20
    lid_in_v0, lid_in_v1 = 5.40, MINI_SLANT - WALL_OUT - 0.50

    # 1. Single monolithic outer shell (Y = MINI_Y_NOSE..OUT_Y1, R4.5 at front & rear corners only -> flush straight side walls!)
    bot_env = loft_rounded_rect_layers([
        (0.00,  OUT_X0 + 0.60, MINI_Y_NOSE + 0.60, OUT_X1 - 0.60, OUT_Y1 - 0.60, OUT_R - 0.60),
        (0.60,  OUT_X0,        MINI_Y_NOSE,        OUT_X1,        OUT_Y1,        OUT_R),
        (14.00, OUT_X0,        MINI_Y_NOSE,        OUT_X1,        OUT_Y1,        OUT_R),
    ], segs=14)

    # Rear horizontal waist cap (Z <= 11.50, 0.50mm waist chamfer) + Front 13.93° unbroken waist cap (n <= -0.02, 0.50mm waist chamfer)
    rear_cap = loft_rounded_rect_layers_2r([
        (-1.00,          OUT_X0 - 2.0,  OUT_Y0 - 0.02, OUT_X1 + 2.0,  OUT_Y1 + 2.0,  0.20, OUT_R),
        (Z_SPLIT - 0.50, OUT_X0,        OUT_Y0 - 0.02, OUT_X1,        OUT_Y1,        0.20, OUT_R),
        (Z_SPLIT,        OUT_X0 + 0.50, OUT_Y0 - 0.02, OUT_X1 - 0.50, OUT_Y1 - 0.50, 0.20, OUT_R - 0.50),
    ], segs=14)
    front_cap = loft_rounded_rect_layers_2r([
        (-15.00, OUT_X0 - 2.0,  -0.02, OUT_X1 + 2.0,  MINI_WAIST_S_NOSE + 3.0,  0.20, OUT_R),
        (-0.52,  OUT_X0,        -0.02, OUT_X1,        MINI_WAIST_S_NOSE,        0.20, OUT_R),
        (-0.02,  OUT_X0 + 0.50, -0.02, OUT_X1 - 0.50, MINI_WAIST_S_NOSE - 0.50, 0.20, OUT_R - 0.50),
    ], segs=14).transform(M_MINI_WAIST_TO_WORLD)
    body = bot_env ^ (rear_cap + front_cap)

    # 2. Carve Rear PCB bay (Z_FLOOR=3.30) + Front Mini Counterweight Vault (Z_floor=2.45 + 0.50mm 45° self-centering rim lead-in!)
    pcb_cav = extrude_poly(rounded_rect_pts_2r(in_x0, in_y0, in_x1, in_y1, 0.80, in_r, segs=12), Z_FLOOR, Z_SPLIT + 1.0)
    vault_cav_base = extrude_poly(
        rounded_rect_pts_2r(in_x0, lid_in_v0, in_x1, lid_in_v1, 0.80, in_r, segs=10),
        1.50, 20.00
    ).transform(M_MINI_LID_TO_WORLD) ^ box(in_x0 - 1.0, MINI_Y_NOSE, PALM_FLOOR_Z, in_x1 + 1.0, -57.95, 20.0)
    # 0.45mm 45-deg self-centering lead-in chamfer around vault rim (n = -0.50 .. +0.30 in waist frame -> 0° overhang upright!)
    vault_lead = loft_rounded_rect_layers_2r([
        (3.60, in_x0,        lid_in_v0,        in_x1,        lid_in_v1,        0.80, in_r),
        (3.10, in_x0 - 0.45, lid_in_v0 - 0.45, in_x1 + 0.45, lid_in_v1 + 0.45, 0.90, in_r + 0.45),
        (2.40, in_x0 - 0.45, lid_in_v0 - 0.45, in_x1 + 0.45, lid_in_v1 + 0.45, 0.90, in_r + 0.45),
    ], segs=10).transform(M_MINI_LID_TO_WORLD) ^ box(in_x0 - 2.0, MINI_Y_NOSE, PALM_FLOOR_Z + 0.20, in_x1 + 2.0, -57.95, 20.0)
    body = body - pcb_cav - vault_cav_base - vault_lead

    # 3. 5x Circular gusseted M2x6 bosses (identical to compact bottom case!)
    for mx, my in MOUNT_HOLES:
        body = body + cyl(mx, my, Z_FLOOR - 0.2, Z_PCB_BOT, 3.10, 3.10, segs=36)
        body = body + cyl(mx, my, Z_FLOOR - 0.2, Z_FLOOR + 1.30, 3.90, 3.10, segs=36)
    for mx, my in MOUNT_HOLES:
        body = body - cyl(mx, my, 2.60, Z_PCB_BOT + 0.1, 0.825, 0.825, segs=32)
        body = body - cyl(mx, my, Z_PCB_BOT - 0.45, Z_PCB_BOT + 0.1, 0.825, 1.30, segs=32)

    # 4. 4x Hidden internal low-strain snap pockets for top_cover_mini_slope
    pz0, pz1, pz2, pz3 = POCKET_Z
    for x0, x1 in CLIP_FRONT_X:
        prof = [
            (in_y0 + 0.20, pz0), (in_y0 + 0.20, pz3), (in_y0, pz3),
            (in_y0 - POCKET_D, pz2), (in_y0 - POCKET_D, pz1), (in_y0, pz0),
        ]
        body = body - loft_xz_prism(x0 - 0.6, x1 + 0.6, prof)
    for x0, x1 in CLIP_BACK_X:
        prof = [
            (in_y1 - 0.20, pz0), (in_y1, pz0),
            (in_y1 + POCKET_D, pz1), (in_y1 + POCKET_D, pz2),
            (in_y1, pz3), (in_y1 - 0.20, pz3),
        ]
        body = body - loft_xz_prism(x0 - 0.6, x1 + 0.6, prof)

    # 5. 2x Hidden internal low-strain side snap pockets for palm_slope_lid (strict CCW winding in (x, w), 0.15mm seated clearance!)
    pd_lid = 0.60
    pk_l = [
        (in_x0 + 0.20, 4.65), (in_x0 + 0.20, 6.95), (in_x0, 6.95),
        (in_x0 - pd_lid, 6.30), (in_x0 - pd_lid, 5.30), (in_x0, 4.65),
    ]
    pk_r = [
        (in_x1 - 0.20, 4.65), (in_x1, 4.65),
        (in_x1 + pd_lid, 5.30), (in_x1 + pd_lid, 6.30),
        (in_x1, 6.95), (in_x1 - 0.20, 6.95),
    ]
    body = body - loft_yz_prism(MINI_CLIP_V0 - 0.6, MINI_CLIP_V1 + 0.6, pk_l).transform(M_MINI_LID_TO_WORLD)
    body = body - loft_yz_prism(MINI_CLIP_V0 - 0.6, MINI_CLIP_V1 + 0.6, pk_r).transform(M_MINI_LID_TO_WORLD)

    # 6. Rear USB-C U-slot + left/right waist pry grooves + front-center hidden 45° fingernail pry cove (all 0-support!)
    body = body - box(USBC_X0, in_y1 - 0.5, USBC_Z0, USBC_X1, OUT_Y1 + 1.0, Z_SPLIT + 1.0)
    pry_l = loft_rounded_rect_layers([
        (Z_SPLIT - 0.70, OUT_X0 - 0.5, PRY_Y0 + 0.7, OUT_X0 + 0.1, PRY_Y1 - 0.7, 0.2),
        (Z_SPLIT + 0.20, OUT_X0 - 0.5, PRY_Y0,       OUT_X0 + 1.0, PRY_Y1,       0.2),
    ], segs=4)
    pry_r = loft_rounded_rect_layers([
        (Z_SPLIT - 0.70, OUT_X1 - 0.1, PRY_Y0 + 0.7, OUT_X1 + 0.5, PRY_Y1 - 0.7, 0.2),
        (Z_SPLIT + 0.20, OUT_X1 - 1.0, PRY_Y0,       OUT_X1 + 0.5, PRY_Y1,       0.2),
    ], segs=4)
    # Front-center fingernail pry cove: 45° bottom ramp opening cleanly through the sloped front waist (0° overhang upright!)
    pry_f = loft_rounded_rect_layers([
        (1.30, MINI_PRY_X0 + 0.9, MINI_Y_NOSE - 0.5, MINI_PRY_X1 - 0.9, MINI_Y_NOSE + 0.1, 0.2),
        (2.30, MINI_PRY_X0,       MINI_Y_NOSE - 0.5, MINI_PRY_X1,       MINI_Y_NOSE + 1.1, 0.2),
        (3.80, MINI_PRY_X0,       MINI_Y_NOSE - 0.5, MINI_PRY_X1,       MINI_Y_NOSE + 1.1, 0.2),
    ], segs=4)
    body = body - pry_l - pry_r - pry_f
    body = _add_socket_anvils(body)
    body = _cut_foot_recesses(body, FEET_MINI_SLOPE)

    return export_manifold_stl(
        body,
        os.path.join(OUT_DIR, "case_bottom_mini_slope.stl"),
        "In Falsus 6K+Esc v2 16.5-deg Mini-Slope Bottom Case + Vault (0-Support FDM)",
    )


def generate_top_cover_mini_slope(out_path=None):
    """
    3rd Edition — Seamless-Side Textured-PEI Top Cover (`top_cover_mini_slope.stl`, pre-flipped flat face-down 0-support!):
      - Footprint: 148.50 x 77.50 x 17.50 mm (R4.5 rear corners, straight R0.3 front corners -> 100% flush side wall with zero corner shelf!)
      - Plush 3-stage rounded 1.98mm convex front roll (15.6° -> 27.4° -> 40.7°) forming a mirror-symmetric CNC shadow groove with palm_slope_lid
      - 100% independent zero-scratch vertical lift even while palm_slope_lid is installed!
      - Identical keycap windows, Esc bezel sleeve, BOOT/RESET pinholes, USB-C anti-torque saddle & 4x low-strain cantilever clips
    """
    in_x0 = OUT_X0 + WALL_OUT
    in_x1 = OUT_X1 - WALL_OUT
    in_y0 = OUT_Y0 + WALL_OUT
    in_y1 = OUT_Y1 - WALL_OUT
    in_r  = OUT_R - WALL_OUT

    outer_layers = [
        (Z_SPLIT,        OUT_X0 + 0.50, OUT_Y0 + 0.50, OUT_X1 - 0.50, OUT_Y1 - 0.50, 0.30, OUT_R - 0.50),
        (Z_SPLIT + 0.50, OUT_X0,        OUT_Y0,        OUT_X1,        OUT_Y1,        0.30, OUT_R),
        (13.80,          OUT_X0,        OUT_Y0,        OUT_X1,        OUT_Y1,        0.30, OUT_R),
        # Plush 3-stage convex rounded front lip (every stage <= 41° overhang upside-down -> 0 supports!)
        (15.05,          OUT_X0,        OUT_Y0 + 0.35, OUT_X1,        OUT_Y1,        0.30, OUT_R),
        (16.40,          OUT_X0,        OUT_Y0 + 1.05, OUT_X1,        OUT_Y1,        0.30, OUT_R),
        (16.50,          OUT_X0,        OUT_Y0 + 1.12, OUT_X1,        OUT_Y1,        0.30, OUT_R),
        (Z_TOP,          OUT_X0 + 0.90, OUT_Y0 + 1.98, OUT_X1 - 0.90, OUT_Y1 - 0.90, 0.30, OUT_R - 0.90),
    ]
    top = loft_rounded_rect_layers_2r(outer_layers, segs=14)

    cav_layers = [
        (Z_SPLIT - 0.20, in_x0, in_y0,        in_x1, in_y1, 0.80, in_r),
        (13.80,          in_x0, in_y0,        in_x1, in_y1, 0.80, in_r),
        (Z_DECK_BOT,     in_x0, in_y0 + 1.00, in_x1, in_y1, 0.80, in_r),
    ]
    top = top - loft_rounded_rect_layers_2r(cav_layers, segs=12)

    # Internal alignment tongue + 4x independent low-strain cantilever snap clips
    SLIP = 0.20
    TONGUE_T = 1.40
    tx0, tx1 = in_x0 + SLIP, in_x1 - SLIP
    ty0, ty1 = in_y0 + SLIP, in_y1 - SLIP
    tr_out = max(0.8, in_r - SLIP)
    ix0, ix1 = tx0 + TONGUE_T, tx1 - TONGUE_T
    iy0, iy1 = ty0 + TONGUE_T, ty1 - TONGUE_T
    tr_in = max(0.5, tr_out - TONGUE_T)

    tongue = (
        extrude_poly(rounded_rect_pts_2r(tx0, ty0, tx1, ty1, 0.60, tr_out, segs=12), 9.30, Z_DECK_BOT + 0.1)
        - extrude_poly(rounded_rect_pts_2r(ix0, iy0, ix1, iy1, 0.40, tr_in,  segs=12), 9.10, Z_DECK_BOT + 0.3)
    )
    for x0, x1 in CLIP_FRONT_X:
        tongue = tongue - box(x0 - 1.6, ty0 - 0.5, 9.0, x1 + 1.6, iy0 + 0.5, Z_DECK_BOT - 0.1)
    for x0, x1 in CLIP_BACK_X:
        tongue = tongue - box(x0 - 1.6, iy1 - 0.5, 9.0, x1 + 1.6, ty1 + 0.5, Z_DECK_BOT - 0.1)
    tongue = tongue - box(USBC_X0 - 1.0, iy1 - 0.5, 9.0, USBC_X1 + 1.0, OUT_Y1 + 1.0, Z_DECK_BOT + 0.2)
    top = top + tongue

    htip, h0, h1, h2, h3 = HOOK_Z
    for x0, x1 in CLIP_FRONT_X:
        prof = [
            (ty0, Z_DECK_BOT + 0.1), (ty0, h3),
            (ty0 - CLIP_HOOK_OUT, h2), (ty0 - CLIP_HOOK_OUT, h1),
            (ty0, h0), (ty0, htip), (ty0 + CLIP_T, htip), (ty0 + CLIP_T, Z_DECK_BOT + 0.1),
        ]
        top = top + loft_xz_prism(x0, x1, prof)
    for x0, x1 in CLIP_BACK_X:
        prof = [
            (ty1 - CLIP_T, Z_DECK_BOT + 0.1), (ty1 - CLIP_T, htip), (ty1, htip), (ty1, h0),
            (ty1 + CLIP_HOOK_OUT, h1), (ty1 + CLIP_HOOK_OUT, h2), (ty1, h3), (ty1, Z_DECK_BOT + 0.1),
        ]
        top = top + loft_xz_prism(x0, x1, prof)

    # Chamfered keycap windows + Esc sleeve + BOOT/RESET + USB-C saddle + rear port bay + side pry grooves
    def chamfered_window(x0, y0, x1, y1, r=1.80, ch=1.00):
        return loft_rounded_rect_layers([
            (Z_DECK_BOT - 0.5, x0, y0, x1, y1, r),
            (Z_TOP - ch,       x0, y0, x1, y1, r),
            (Z_TOP + 0.2,      x0 - ch - 0.2, y0 - ch - 0.2, x1 + ch + 0.2, y1 + ch + 0.2, r + ch + 0.2),
        ], segs=10)

    top = top - chamfered_window(32.30, -10.50, 110.60, 10.60, r=1.80, ch=1.00)
    top = top - chamfered_window(-1.10, -29.65,  43.95, -8.50, r=1.80, ch=1.00)
    top = top - chamfered_window(32.30, -11.00,  43.95, -8.00, r=0.80, ch=1.00)
    top = top - chamfered_window(79.90, -48.70, 134.45, -27.50, r=2.00, ch=1.00)

    esc_sleeve = cyl(ESC_POS[0], ESC_POS[1], 14.00, Z_DECK_BOT + 0.40, 6.80, 6.80, segs=48)
    top = top + esc_sleeve
    top = top - cyl(ESC_POS[0], ESC_POS[1], 13.80, Z_TOP + 0.20, 5.20, 5.20, segs=48)
    top = top - cyl(ESC_POS[0], ESC_POS[1], 15.20, Z_TOP + 0.20, 5.20, 7.70, segs=48)

    top = _cut_boot_reset_features(top)
    top = _add_usbc_cradle(top)
    top = top - box(USBC_X0, in_y1, Z_SPLIT - 0.5, USBC_X1, OUT_Y1 + 1.0, Z_TOP + 0.5)

    pry_l = loft_rounded_rect_layers([
        (Z_SPLIT - 0.20, OUT_X0 - 0.5, PRY_Y0,       OUT_X0 + 1.0, PRY_Y1,       0.2),
        (Z_SPLIT + 0.70, OUT_X0 - 0.5, PRY_Y0 + 0.7, OUT_X0 + 0.1, PRY_Y1 - 0.7, 0.2),
    ], segs=4)
    pry_r = loft_rounded_rect_layers([
        (Z_SPLIT - 0.20, OUT_X1 - 1.0, PRY_Y0,       OUT_X1 + 0.5, PRY_Y1,       0.2),
        (Z_SPLIT + 0.70, OUT_X1 - 0.1, PRY_Y0 + 0.7, OUT_X1 + 0.5, PRY_Y1 - 0.7, 0.2),
    ], segs=4)
    top = top - pry_l - pry_r

    # Pre-flip 180 deg around X axis so flat top deck (Z=17.50) sits flat at Z_print=0.0 on PEI bed!
    # Exact inverse in 3D viewer: y_world = 2*Y_MID - y_stl (Y_MID = -18.75 -> -37.50 - y_stl), z_world = 17.50 - z_stl
    y_mid = 0.5 * (OUT_Y0 + OUT_Y1)  # -18.75
    flip_mat = np.array([
        [1.0,  0.0,  0.0, 0.0],
        [0.0, -1.0,  0.0, 2.0 * y_mid],
        [0.0,  0.0, -1.0, Z_TOP],
    ], dtype=np.float64)
    top_print = top.transform(flip_mat)

    return export_manifold_stl(
        top_print,
        out_path or os.path.join(OUT_DIR, "top_cover_mini_slope.stl"),
        "In Falsus 6K+Esc v2 Mini-Slope Flush-Side Top Cover (PEI Face-Down 0-Support)",
    )


def generate_palm_slope_lid(engrave_text="", engrave_size=None, engrave_depth=0.40, engrave_font=None,
                            engrave_zone=None, engrave_x=None, engrave_y=None, engrave_rot=None, out_path=None):
    """
    3rd Edition — 16.5-deg Textured-PEI Face-Down Snap-On Palm Lid (`palm_slope_lid.stl`, 0-support!):
      - Entire 148.5 x 35.3mm ergonomic 16.5° palm surface sits 100% FLAT FACE-DOWN on Textured PEI (w=0)!
      - Mirror 3-stage rounded rear crest (tangent to top_cover_mini_slope at 16.5°, 0.50mm clearance -> 0.000mm^3 scratch risk!)
      - 2-stage rounded soft front palm-exit lip (Z=5.8mm -> zero carpal tunnel cliff!)
      - Continuous unbroken 13.93° CNC waist chamfer + 45° self-centering alignment tongue + 2x low-strain side snap clips
      - Hidden front-center fingernail pry cove + optional 0-deg overhang PEI-face bottom-right 3D boolean engraving!
    """
    in_x0 = OUT_X0 + WALL_OUT
    in_x1 = OUT_X1 - WALL_OUT
    in_r  = OUT_R - WALL_OUT
    lid_in_v0, lid_in_v1 = 5.40, MINI_SLANT - WALL_OUT - 0.50

    # 1. Outer body in PEI print coords (u=X, v=along slope 0..38.05, w=0 ON TEXTURED PEI BED!)
    lid_raw = loft_rounded_rect_layers_2r([
        (0.00, OUT_X0 + 0.90, 1.22, OUT_X1 - 0.90, 36.55, 0.30, OUT_R - 0.90),
        (0.80, OUT_X0 + 0.15, 0.52, OUT_X1 - 0.15, 37.30, 0.30, OUT_R - 0.15),
        (1.40, OUT_X0,        0.42, OUT_X1,        37.75, 0.30, OUT_R),
        (2.00, OUT_X0,        0.60, OUT_X1,        MINI_SLANT, 0.30, OUT_R),
        (6.40, OUT_X0,        1.92, OUT_X1,        MINI_SLANT, 0.30, OUT_R),
    ], segs=14)

    # Trim bottom rim cleanly along the continuous 13.93° waist plane (n >= +0.02, 0.50mm matching CNC V-groove chamfer!)
    lid_waist_keep = loft_rounded_rect_layers_2r([
        (0.02,  OUT_X0 + 0.50, 0.25, OUT_X1 - 0.50, MINI_WAIST_S_NOSE - 0.50, 0.30, OUT_R - 0.50),
        (0.52,  OUT_X0,        0.00, OUT_X1,        MINI_WAIST_S_NOSE,        0.30, OUT_R),
        (14.00, OUT_X0 - 2.0, -2.00, OUT_X1 + 2.0,  MINI_WAIST_S_NOSE + 3.0,  0.30, OUT_R),
    ], segs=14).transform(M_MINI_WAIST_TO_WORLD).transform(M_WORLD_TO_MINI_LID)
    lid_outer = lid_raw ^ lid_waist_keep

    # 2. Hollow underside cavity (leaves rigid 2.20mm solid PEI top palm deck!)
    lid = lid_outer - extrude_poly(
        rounded_rect_pts_2r(in_x0, lid_in_v0, in_x1, lid_in_v1, 0.80, in_r, segs=10),
        2.20, 9.00
    )

    # 3. 3-sided alignment tongue (Left/Right/Rear; ends at v=28.8 clear of Z=2.45 floor) with 0.45mm 45° self-centering lead-in!
    SLIP = 0.20
    TONGUE_T = 1.40
    tx0, tx1 = in_x0 + SLIP, in_x1 - SLIP
    tv0, tv1 = lid_in_v0 + SLIP, 28.80
    tongue_out = loft_rounded_rect_layers_2r([
        (2.10, tx0,        tv0,        tx1,        tv1,        0.60, 0.60),
        (4.40, tx0,        tv0,        tx1,        tv1,        0.60, 0.60),
        (4.90, tx0 + 0.45, tv0 + 0.45, tx1 - 0.45, tv1 - 0.45, 0.40, 0.40),
    ], segs=10)
    tongue_in = extrude_poly(
        rounded_rect_pts_2r(tx0 + TONGUE_T, tv0 + TONGUE_T, tx1 - TONGUE_T, tv1 + 2.0, 0.40, 0.40, segs=10),
        2.00, 5.20
    )
    tongue = tongue_out - tongue_in
    tongue = tongue - box(tx0 - 0.5, MINI_CLIP_V0 - 1.5, 2.30, tx0 + TONGUE_T + 0.5, MINI_CLIP_V1 + 1.5, 5.20)
    tongue = tongue - box(tx1 - TONGUE_T - 0.5, MINI_CLIP_V0 - 1.5, 2.30, tx1 + 0.5, MINI_CLIP_V1 + 1.5, 5.20)
    lid = lid + tongue

    # 4. 2x Low-strain 42° dual-ramp left/right cantilever snap clips (0.45mm net engagement inside 0.60mm pocket -> 0.15mm clearance!)
    hook_out = 0.65
    prof_l = [
        (tx0, 2.10), (tx0 + CLIP_T, 2.10), (tx0 + CLIP_T, 7.15), (tx0 + 0.25, 7.15),
        (tx0, 6.80), (tx0 - hook_out, 6.15), (tx0 - hook_out, 5.45), (tx0, 4.80),
    ]
    prof_r = [
        (tx1 - CLIP_T, 2.10), (tx1, 2.10), (tx1, 4.80), (tx1 + hook_out, 5.45),
        (tx1 + hook_out, 6.15), (tx1, 6.80), (tx1 - 0.25, 7.15), (tx1 - CLIP_T, 7.15),
    ]
    lid = lid + loft_yz_prism(MINI_CLIP_V0, MINI_CLIP_V1, prof_l) + loft_yz_prism(MINI_CLIP_V0, MINI_CLIP_V1, prof_r)

    # 5. Matching upper half of hidden front-center fingernail pry cove (45° ramp -> 0° overhang in lid print space!)
    pry_lid = loft_rounded_rect_layers([
        (2.40, MINI_PRY_X0 + 0.8, MINI_SLANT - 0.1, MINI_PRY_X1 - 0.8, MINI_SLANT + 1.0, 0.2),
        (3.30, MINI_PRY_X0,       MINI_SLANT - 1.0, MINI_PRY_X1,       MINI_SLANT + 1.0, 0.2),
        (4.50, MINI_PRY_X0,       MINI_SLANT - 1.0, MINI_PRY_X1,       MINI_SLANT + 1.0, 0.2),
    ], segs=4)
    lid = lid - pry_lid

    # 6. Optional Custom Name Engraving directly on Textured-PEI Face (w = 0..depth_mm -> 0° overhang!)
    if engrave_text and engrave_text.strip():
        engr = build_minislope_engrave_solid(
            engrave_text, size_mm=engrave_size, depth_mm=engrave_depth, font_path=engrave_font,
            zone_id=engrave_zone, pos_x=engrave_x, pos_y=engrave_y, rot_deg=engrave_rot,
        )
        if engr is not None:
            lid = lid - engr
            print(f"  Applied 16.5-deg PEI palm-lid engraving: {engrave_text!r} (depth={engrave_depth:.2f}mm)")

    return export_manifold_stl(
        lid,
        out_path or os.path.join(OUT_DIR, "palm_slope_lid.stl"),
        "In Falsus 6K+Esc v2 16.5-deg Textured-PEI Snap-On Palm Lid (0-Support)",
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Generate v2 CNC-Style Flush 0-Support Enclosure STLs")
    ap.add_argument("--engrave", default="", help="Optional custom name/text engraved on any edition PEI safe zone (Chinese + Latin)")
    ap.add_argument("--engrave-size", type=float, default=None, help="Cap height in mm (default: 9.0/8.5mm CJK, 6.5/7.0mm Latin)")
    ap.add_argument("--engrave-depth", type=float, default=0.40, help="Recess depth in mm (default: 0.40mm = 2 layers)")
    ap.add_argument("--engrave-font", default=None, help="Optional path to custom bold TTF/OTF/TTC font")
    ap.add_argument("--engrave-zone", default=None, help="Safe engraving zone id (palm/deck_bl/slope/deck_tr)")
    ap.add_argument("--engrave-x", type=float, default=None, help="Custom center X (surface-local u, mm), auto-clamped to safe zone")
    ap.add_argument("--engrave-y", type=float, default=None, help="Custom center Y (surface-local v, mm), auto-clamped to safe zone")
    ap.add_argument("--engrave-rot", type=float, default=None, help="CCW rotation angle in degrees (-180..180)")
    ap.add_argument("--only-compact-top", action="store_true", help="Only regenerate top_cover_pla.stl (fast custom engraving mode)")
    ap.add_argument("--only-palm-top", action="store_true", help="Only regenerate top_cover_palmrest.stl (fast custom engraving mode)")
    ap.add_argument("--only-minislope-lid", "--only-minislope-top", dest="only_minislope_lid", action="store_true",
                    help="Only regenerate palm_slope_lid.stl (fast custom engraving mode)")
    ap.add_argument("--out", default=None, help="Custom output path when using --only-*")
    args = ap.parse_args()

    engr_kw = dict(
        engrave_text=args.engrave,
        engrave_size=args.engrave_size,
        engrave_depth=args.engrave_depth,
        engrave_font=args.engrave_font,
        engrave_zone=args.engrave_zone,
        engrave_x=args.engrave_x,
        engrave_y=args.engrave_y,
        engrave_rot=args.engrave_rot,
    )

    print("=== Generating v2 CNC-Style Flush 0-Support Enclosure STLs (manifold3d) ===")
    if args.only_compact_top:
        generate_top_cover(**engr_kw, out_path=args.out)
    elif args.only_palm_top:
        generate_top_cover_palmrest(**engr_kw, out_path=args.out)
    elif args.only_minislope_lid:
        generate_palm_slope_lid(**engr_kw, out_path=args.out)
    else:
        generate_bottom_case()
        generate_plate_stl()
        generate_top_cover(**engr_kw)
        generate_bottom_palmrest()
        generate_top_cover_palmrest(**engr_kw)
        generate_bottom_mini_slope()
        generate_top_cover_mini_slope()
        generate_palm_slope_lid(**engr_kw)
    print("All v2 Compact + Flat Palm-Rest + 16.5-deg Dual-PEI Mini-Slope STLs generated and verified watertight (NoError)!")
