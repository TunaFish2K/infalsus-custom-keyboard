#!/usr/bin/env python3
"""
Build all real high-detail 3D GLB models, print-ready STLs, and high-res PCB silkscreen textures
for the In Falsus 6K+Esc v2 Interactive 3D Studio Web App.

Run via:
  export UV_INDEX_URL=https://mirrors.aliyun.com/pypi/simple
  uv run --with manifold3d --with numpy --with trimesh --with cascadio --with pillow python3 web/scripts/build_assets.py
"""

import math
import os
import shutil
import struct
import sys
import numpy as np
import manifold3d as m3d
import trimesh
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STL_SRC = os.path.join(ROOT, "dist", "stl")
PUB_DIR = os.path.join(ROOT, "web", "public")
MOD_DIR = os.path.join(PUB_DIR, "models")
STL_PUB = os.path.join(PUB_DIR, "stl")
TEX_DIR = os.path.join(PUB_DIR, "textures")
for d in (MOD_DIR, STL_PUB, TEX_DIR):
    os.makedirs(d, exist_ok=True)

sys.path.insert(0, os.path.join(ROOT, "cad"))
sys.path.insert(0, os.path.join(ROOT, "eda"))
import generate_cad as cad  # noqa: E402
import generate_kicad as eda  # noqa: E402

U = 19.05


def m3d_to_trimesh(m: m3d.Manifold, color_rgba=(180, 185, 195, 255), metallic=0.05, roughness=0.55, name="part"):
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties[:, :3], dtype=np.float32)
    faces = np.asarray(mesh.tri_verts, dtype=np.uint32)
    tm = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    mat = trimesh.visual.material.PBRMaterial(
        name=name,
        baseColorFactor=[c / 255.0 for c in color_rgba],
        metallicFactor=float(metallic),
        roughnessFactor=float(roughness),
    )
    tm.visual = trimesh.visual.TextureVisuals(material=mat)
    return tm


def export_scene_glb(parts, out_path):
    """Export a list of (name, trimesh.Trimesh) as a clean multi-material GLB."""
    scene = trimesh.Scene()
    for name, tm in parts:
        scene.add_geometry(tm, node_name=name, geom_name=name)
    data = scene.export(file_type="glb")
    with open(out_path, "wb") as f:
        f.write(data)
    print(f"  GLB: {os.path.basename(out_path):30s} {len(data)/1024:7.1f} KB ({len(parts)} parts)")


def load_stl_manifold(path):
    with open(path, "rb") as f:
        f.read(80)
        n = struct.unpack("<I", f.read(4))[0]
        raw = np.frombuffer(f.read(n * 50), dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    verts = raw["v"].reshape(-1, 3)
    uv, inv = np.unique(np.round(verts, 5), axis=0, return_inverse=True)
    return m3d.Manifold(m3d.Mesh(vert_properties=uv.astype(np.float32), tri_verts=inv.reshape(-1, 3).astype(np.uint32)))


def unflip_x(m, y0, y1, z_top):
    yc = 0.5 * (y0 + y1)
    return m.translate([0, -yc, 0]).rotate([180, 0, 0]).translate([0, yc, z_top])


def box(x0, y0, z0, x1, y1, z1):
    return m3d.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def cyl(cx, cy, z0, z1, r_bot, r_top=None, segs=28):
    if r_top is None:
        r_top = r_bot
    return m3d.Manifold.cylinder(z1 - z0, r_bot, r_top, segs).translate([cx, cy, z0])


def capsule_2d(x0, y0, x1, y1, r, segs=14):
    c0 = m3d.CrossSection.circle(r, segs).translate([x0, y0])
    c1 = m3d.CrossSection.circle(r, segs).translate([x1, y1])
    return m3d.CrossSection.batch_hull([c0, c1])


def sweep_wire_3d(pts, r, segs=12):
    """Build a smooth 3D tube along polyline pts using convex hulls of spheres at consecutive points."""
    solids = []
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        s0 = m3d.Manifold.sphere(r, segs).translate(p0)
        s1 = m3d.Manifold.sphere(r, segs).translate(p1)
        solids.append(m3d.Manifold.batch_hull([s0, s1]))
    res = solids[0]
    for s in solids[1:]:
        res = res + s
    return res


# ==================== 1. REAL ENCLOSURE & PLATE MODELS ====================
def build_enclosure_assets():
    print("\n[1/7] Exporting real v2 enclosure & plate STLs + GLBs (Compact / Palm-Rest / Mini-Slope)...")
    stl_files = [
        "case_bottom_0deg_fdm_flat.stl",
        "case_bottom_palmrest.stl",
        "case_bottom_mini_slope.stl",
        "plate_1.6mm_pla.stl",
        "top_cover_pla.stl",
        "top_cover_palmrest.stl",
        "top_cover_mini_slope.stl",
        "palm_slope_lid.stl",
    ]
    for fn in stl_files:
        shutil.copy2(os.path.join(STL_SRC, fn), os.path.join(STL_PUB, fn))

    # Convert to exact assembly-space GLBs directly from single-source CAD constants!
    bot_c = load_stl_manifold(os.path.join(STL_SRC, "case_bottom_0deg_fdm_flat.stl"))
    bot_p = load_stl_manifold(os.path.join(STL_SRC, "case_bottom_palmrest.stl"))
    bot_m = load_stl_manifold(os.path.join(STL_SRC, "case_bottom_mini_slope.stl"))
    plate = unflip_x(load_stl_manifold(os.path.join(STL_SRC, "plate_1.6mm_pla.stl")), cad.PCB_Y0 + 0.25, cad.PCB_Y1 - 0.25, 14.10)
    top_c = unflip_x(load_stl_manifold(os.path.join(STL_SRC, "top_cover_pla.stl")), cad.OUT_Y0, cad.OUT_Y1, cad.Z_TOP)
    top_p = unflip_x(load_stl_manifold(os.path.join(STL_SRC, "top_cover_palmrest.stl")), cad.PALM_Y0, cad.OUT_Y1, cad.Z_TOP)
    top_m = unflip_x(load_stl_manifold(os.path.join(STL_SRC, "top_cover_mini_slope.stl")), cad.OUT_Y0, cad.OUT_Y1, cad.Z_TOP)
    lid_m = load_stl_manifold(os.path.join(STL_SRC, "palm_slope_lid.stl")).transform(cad.M_MINI_LID_TO_WORLD)

    export_scene_glb([("case_bottom_compact", m3d_to_trimesh(bot_c, (38, 42, 50, 255), 0.05, 0.52, "case_bottom"))],
                     os.path.join(MOD_DIR, "case_bottom_compact.glb"))
    export_scene_glb([("case_bottom_palmrest", m3d_to_trimesh(bot_p, (38, 42, 50, 255), 0.05, 0.52, "case_bottom"))],
                     os.path.join(MOD_DIR, "case_bottom_palmrest.glb"))
    export_scene_glb([("case_bottom_mini_slope", m3d_to_trimesh(bot_m, (38, 42, 50, 255), 0.05, 0.52, "case_bottom"))],
                     os.path.join(MOD_DIR, "case_bottom_mini_slope.glb"))
    export_scene_glb([("plate", m3d_to_trimesh(plate, (226, 232, 240, 255), 0.04, 0.48, "plate"))],
                     os.path.join(MOD_DIR, "plate.glb"))
    export_scene_glb([("top_cover_compact", m3d_to_trimesh(top_c, (52, 58, 68, 255), 0.05, 0.50, "top_cover"))],
                     os.path.join(MOD_DIR, "top_cover_compact.glb"))
    export_scene_glb([("top_cover_palmrest", m3d_to_trimesh(top_p, (52, 58, 68, 255), 0.05, 0.50, "top_cover"))],
                     os.path.join(MOD_DIR, "top_cover_palmrest.glb"))
    export_scene_glb([("top_cover_mini_slope", m3d_to_trimesh(top_m, (52, 58, 68, 255), 0.05, 0.50, "top_cover"))],
                     os.path.join(MOD_DIR, "top_cover_mini_slope.glb"))
    export_scene_glb([("palm_slope_lid", m3d_to_trimesh(lid_m, (52, 58, 68, 255), 0.05, 0.50, "palm_slope_lid"))],
                     os.path.join(MOD_DIR, "palm_slope_lid.glb"))


# ==================== 2. OFFICIAL WAVESHARE RP2040-ZERO STEP -> GLB ====================
def build_rp2040_asset():
    print("\n[2/7] Converting official Waveshare RP2040_Zero.stp -> rp2040_zero.glb...")
    stp_path = "/tmp/RP2040_Zero.stp"
    out_glb = os.path.join(MOD_DIR, "rp2040_zero.glb")
    if not os.path.isfile(stp_path):
        print("  INFO: /tmp/RP2040_Zero.stp not found; keeping existing rp2040_zero.glb.")
        return
    try:
        import cascadio  # noqa: F401
    except ImportError:
        if os.path.isfile(out_glb):
            print("  INFO: cascadio not installed; keeping existing rp2040_zero.glb.")
            return
        raise

    scene = trimesh.load(stp_path, tol_linear=0.14, tol_angular=0.55)
    # In Waveshare RP2040_Zero.stp (meters -> ×1000 mm):
    # BOARD X: -0.059..17.959 (center 8.950), Pin5 Y = 11.850, BOARD Z: -1.091..0.000
    # We shift so Pin5=(0,0) and RP2040 PCB bottom face sits at Z=0.000 (underside QFN56/LDO/Flash go Z=-1.0..0.0!)
    T = np.eye(4)
    T[0, 0] = T[1, 1] = T[2, 2] = 1000.0
    T[0, 3] = -8.950
    T[1, 3] = -11.850
    T[2, 3] = +1.091

    out_scene = trimesh.Scene()
    # Group sub-meshes by visual material role for crisp WebGL look + low draw calls
    buckets = {
        "rp_pcb": ([], (18, 52, 118, 255), 0.12, 0.38),
        "rp_usbc_metal": ([], (208, 214, 222, 255), 0.88, 0.24),
        "rp_ic_black": ([], (26, 28, 34, 255), 0.15, 0.42),
        "rp_btn_cap": ([], (238, 234, 224, 255), 0.02, 0.35),
        "rp_btn_metal": ([], (192, 198, 206, 255), 0.78, 0.30),
        "rp_led": ([], (230, 240, 220, 255), 0.05, 0.25),
        "rp_smd_silver": ([], (185, 190, 196, 255), 0.72, 0.32),
    }

    for node_name in scene.graph.nodes_geometry:
        mat_world, geom_name = scene.graph[node_name]
        g = scene.geometry[geom_name].copy()
        g.apply_transform(T @ mat_world)
        # Classify by geometry/node name and position
        nm = (node_name + " " + geom_name).upper()
        bmin, bmax = g.bounds
        cx, cy, cz = 0.5 * (bmin + bmax)
        if "BOARD" in nm:
            key = "rp_pcb"
        elif "698B116" in nm or "TYPE_C" in nm or (cy > 5.0 and cz > 1.3):
            key = "rp_usbc_metal" if (bmax[2] - bmin[2]) > 0.8 or cz > 2.0 else "rp_ic_black"
        elif "TS-1185" in nm or "KEY1" in nm or "KEY2" in nm:
            # Separate top white plunger from switch housing by Z
            if cz > 2.0 or bmax[2] > 2.4:
                key = "rp_btn_cap"
            else:
                key = "rp_btn_metal"
        elif "RP2040" in nm or "U3" in nm or "8MA3" in nm or "U2" in nm or "U1" in nm or "K_X_F6RPER" in nm:
            key = "rp_ic_black"
        elif "763420864" in nm or "L1" in nm:
            key = "rp_led"
        elif "CHIP_CAP" in nm or "V0201" in nm:
            # Skip ultra-tiny 0201 passives (<0.8mm) with huge face counts to keep GLB snappy
            if len(g.faces) > 300 and max(bmax - bmin) < 1.2:
                continue
            key = "rp_smd_silver"
        else:
            key = "rp_smd_silver" if cz > 1.0 else "rp_ic_black"
        buckets[key][0].append(g)

    # Add crisp white round plungers explicitly on KEY1 (-4.50, -4.25) & KEY2 (+4.50, -4.25) so they pop cleanly
    # and add 18 gold castellated edge half-moon pads at ±8.95mm!
    gold_pads = None
    for side in (-1, 1):
        for i in range(9):
            py = 10.16 - i * 2.54
            pad = cyl(side * 8.65, py, -0.04, 1.13, 0.62, 0.62, segs=12)
            gold_pads = pad if gold_pads is None else (gold_pads + pad)

    parts = []
    for k, (meshes, rgba, met, rough) in buckets.items():
        if not meshes:
            continue
        merged = trimesh.util.concatenate(meshes)
        mat = trimesh.visual.material.PBRMaterial(
            name=k, baseColorFactor=[c / 255.0 for c in rgba],
            metallicFactor=met, roughnessFactor=rough,
        )
        merged.visual = trimesh.visual.TextureVisuals(material=mat)
        parts.append((k, merged))

    # Crisp gold castellated half-holes
    parts.append(("rp_castellated_gold", m3d_to_trimesh(gold_pads, (218, 178, 72, 255), 0.90, 0.25, "rp_gold")))
    # Crisp white plungers at exact Waveshare STEP coordinates (-4.50, -4.25) & (+4.50, -4.25)
    plunger_l = cyl(-4.50, -4.25, 2.0, 3.25, 1.45, 1.40, segs=24)
    plunger_r = cyl(+4.50, -4.25, 2.0, 3.25, 1.45, 1.40, segs=24)
    parts.append(("rp_boot_reset_caps", m3d_to_trimesh(plunger_l + plunger_r, (242, 238, 228, 255), 0.02, 0.30, "rp_caps")))

    export_scene_glb(parts, out_glb)


# ==================== 3. REAL V2 PCB (SINGLE-SOURCE FROM eda/generate_kicad.py!) ====================
def build_pcb_assets():
    print(f"\n[3/7] Building real v2 PCB GLB ({eda.CUT_W:.1f}x{eda.CUT_H:.1f}mm top-open U-notch + 18x Ø{eda.RP_PAD_DRILL:.1f}mm dual PTH pads)...")
    # PCB in CAD coords: X = -3.00..136.50, Y = -51.00..15.00, Z = 0.00..1.60 (placed at Z_PCB_BOT=7.50 in assembly)
    board = cad.extrude_poly(cad.rounded_rect_pts(cad.PCB_X0, cad.PCB_Y0, cad.PCB_X1, cad.PCB_Y1, cad.PCB_R, segs=12), 0.0, 1.60)

    # Cut REAL top-open U-notch directly from eda/generate_kicad.py constants!
    ux, uy = eda.RP_CAD
    notch_x0 = ux - eda.CUT_W / 2.0
    notch_x1 = ux + eda.CUT_W / 2.0
    notch_y_bot = cad.PCB_Y1 - eda.CUT_H  # 15.00 - 22.00 = -7.00 mm
    notch_poly = cad.rounded_rect_pts_2r(notch_x0, notch_y_bot, notch_x1, cad.PCB_Y1 + 2.0, eda.CUT_R, 0.2, segs=10)
    board = board - cad.extrude_poly(notch_poly, -0.4, 2.0)

    # Cut 5x M2 holes (Ø2.2)
    for mx, my in cad.MOUNT_HOLES:
        board = board - cyl(mx, my, -0.4, 2.0, 1.10, 1.10, segs=24)

    # Cut 6x MX switches (center Ø3.99, 5-pin Ø1.70, Kailh posts Ø3.05) + 2x stabs (large Ø3.99, small Ø3.05)
    pad_solids = []
    for cx, cy, u_w, has_stab, name in cad.KEYS:
        board = board - cyl(cx, cy, -0.4, 2.0, 1.995, 1.995, segs=24)
        board = board - cyl(cx - 5.08, cy, -0.4, 2.0, 0.85, 0.85, segs=16)
        board = board - cyl(cx + 5.08, cy, -0.4, 2.0, 0.85, 0.85, segs=16)
        board = board - cyl(cx - 3.81, cy + 2.54, -0.4, 2.0, 1.525, 1.525, segs=20)
        board = board - cyl(cx + 2.54, cy + 5.08, -0.4, 2.0, 1.525, 1.525, segs=20)
        # Widened B.Cu Kailh 1511 SMD pads (2.95 x 2.60 mm)
        pad_solids.append(box(cx - 7.76 - 1.475, cy + 2.54 - 1.30, -0.06, cx - 7.76 + 1.475, cy + 2.54 + 1.30, 0.02))
        pad_solids.append(box(cx + 6.49 - 1.475, cy + 5.08 - 1.30, -0.06, cx + 6.49 + 1.475, cy + 5.08 + 1.30, 0.02))
        if has_stab:
            for sx in (-11.938, 11.938):
                board = board - cyl(cx + sx, cy + 6.985, -0.4, 2.0, 1.525, 1.525, segs=20)
                board = board - cyl(cx + sx, cy - 8.255, -0.4, 2.0, 1.995, 1.995, segs=24)

    # Cut 4x Esc PTH holes (Ø1.30) + annular rings
    ex, ey = cad.ESC_POS
    for dx in (-2.50, 2.50):
        for dy in (-6.25, 6.25):
            board = board - cyl(ex + dx, ey + dy, -0.4, 2.0, 0.65, 0.65, segs=16)
            ring = cyl(ex + dx, ey + dy, -0.05, 1.65, 1.15, 1.15, segs=18) - cyl(ex + dx, ey + dy, -0.2, 1.8, 0.65, 0.65, segs=16)
            pad_solids.append(ring)

    # 18x Dual-Purpose PTH Oblong Pads directly from eda/generate_kicad.py (Ø1.00mm drill @ ±7.62mm, 3.60x1.65mm copper!)
    dr_r = eda.RP_PAD_DRILL / 2.0
    ov_r = eda.RP_PAD_H / 2.0
    ov_dx = max(0.0, (eda.RP_PAD_W - eda.RP_PAD_H) / 2.0)
    for side in (-1, 1):
        px = ux + side * eda.RP_PAD_LX
        for i in range(9):
            py = uy + 10.16 - i * 2.54
            hole = cyl(px, py, -0.4, 2.0, dr_r, dr_r, segs=16)
            board = board - hole
            pad_cs = capsule_2d(px - ov_dx, py, px + ov_dx, py, ov_r, segs=14)
            top_pad = m3d.Manifold.extrude(pad_cs, 0.08).translate([0, 0, 1.58])
            bot_pad = m3d.Manifold.extrude(pad_cs, 0.08).translate([0, 0, -0.06])
            barrel  = cyl(px, py, -0.05, 1.65, dr_r + 0.14, dr_r + 0.14, segs=16)
            pad_solids.append((top_pad + bot_pad + barrel) - hole)

    pads_union = pad_solids[0]
    for ps in pad_solids[1:]:
        pads_union = pads_union + ps

    export_scene_glb([
        ("pcb_substrate", m3d_to_trimesh(board, (20, 92, 54, 255), 0.12, 0.36, "pcb_substrate")),
        ("pcb_pads", m3d_to_trimesh(pads_union, (216, 182, 86, 255), 0.90, 0.24, "pcb_pads")),
    ], os.path.join(MOD_DIR, "pcb_v2.glb"))

    # Render crisp 2232x1056 transparent silkscreen overlay PNGs for Top & Bottom faces!
    W_MM, H_MM = 139.50, 66.00
    PX = 16  # 16 px/mm -> 2232 x 1056
    IW, IH = int(round(W_MM * PX)), int(round(H_MM * PX))

    def to_top_px(x, y):
        return (int(round((x - cad.PCB_X0) * PX)), int(round((cad.PCB_Y1 - y) * PX)))

    def to_bot_px(x, y):
        return (int(round((cad.PCB_X1 - x) * PX)), int(round((cad.PCB_Y1 - y) * PX)))

    font_candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        os.path.join(PUB_DIR, "fonts", "latin-bold.ttf"),
    ]
    font_path = next((fp for fp in font_candidates if os.path.isfile(fp)), None)
    if font_path:
        f_sm = ImageFont.truetype(font_path, 22)
        f_md = ImageFont.truetype(font_path, 28)
        f_xs = ImageFont.truetype(font_path, 16)
    else:
        f_sm = f_md = f_xs = ImageFont.load_default()

    # TOP SILKSCREEN PNG
    im_t = Image.new("RGBA", (IW, IH), (0, 0, 0, 0))
    dt = ImageDraw.Draw(im_t)
    for cx, cy, u_w, has_stab, name in cad.KEYS:
        p0 = to_top_px(cx - 7.0, cy + 7.0)
        p1 = to_top_px(cx + 7.0, cy - 7.0)
        dt.rectangle([p0, p1], outline=(245, 248, 252, 230), width=3)
        tx, ty = to_top_px(cx, cy - 8.4)
        dt.text((tx, ty), name, fill=(245, 248, 252, 235), font=f_sm, anchor="mm")
    dt.rectangle([to_top_px(ex - 6.0, ey + 6.0), to_top_px(ex + 6.0, ey - 6.0)], outline=(245, 248, 252, 230), width=3)
    dt.text(to_top_px(ex, ey), "Esc", fill=(245, 248, 252, 220), font=f_sm, anchor="mm")
    # RP2040 bottom alignment line + labels cleanly BELOW top-open U-notch (zero silkscreen over milled notch!)
    dt.line([to_top_px(ux - 5.2, -8.50), to_top_px(ux + 5.2, -8.50)], fill=(245, 248, 252, 230), width=3)
    dt.text(to_top_px(ux, -7.80), "RP2040-Zero", fill=(245, 248, 252, 220), font=f_xs, anchor="mm")
    dt.text(to_top_px(ux, -10.20), "USB-C ^", fill=(245, 248, 252, 235), font=f_xs, anchor="mm")
    for mx, my in cad.MOUNT_HOLES:
        cxp, cyp = to_top_px(mx, my)
        r = int(2.3 * PX)
        dt.ellipse([cxp - r, cyp - r, cxp + r, cyp + r], outline=(245, 248, 252, 220), width=3)
    dt.text(to_top_px(36.25, -46.0), "TunaFish2K/infalsus-custom-keyboard", fill=(245, 248, 252, 245), font=f_md, anchor="mm")
    im_t.save(os.path.join(TEX_DIR, "pcb_top_silk.png"))

    # BOTTOM SILKSCREEN PNG
    im_b = Image.new("RGBA", (IW, IH), (0, 0, 0, 0))
    db = ImageDraw.Draw(im_b)
    for cx, cy, u_w, has_stab, name in cad.KEYS:
        # Kailh socket silkscreen frame on back
        p0 = to_bot_px(cx + 6.6, cy + 7.4)
        p1 = to_bot_px(cx - 6.6, cy + 0.2)
        db.rectangle([p0, p1], outline=(245, 248, 252, 220), width=3)
        tx, ty = to_bot_px(cx, cy - 4.2)
        db.text((tx, ty), f"{name} (Kailh 1511)", fill=(245, 248, 252, 210), font=f_xs, anchor="mm")
    for mx, my in cad.MOUNT_HOLES:
        cxp, cyp = to_bot_px(mx, my)
        r = int(2.3 * PX)
        db.ellipse([cxp - r, cyp - r, cxp + r, cyp + r], outline=(245, 248, 252, 220), width=3)
    db.text(to_bot_px(36.25, -46.0), "TunaFish2K/infalsus-custom-keyboard:v2", fill=(245, 248, 252, 245), font=f_md, anchor="mm")
    im_b.save(os.path.join(TEX_DIR, "pcb_bot_silk.png"))
    print("  Textures: pcb_top_silk.png, pcb_bot_silk.png (2232x1056 RGBA)")


# ==================== 4. REAL KAILH 1511 HOTSWAP SOCKET ====================
def build_kailh_asset():
    print("\n[4/7] Building real Kailh PG151101S11 hotswap socket GLB...")
    # Local coords: switch center = (0,0), PCB bottom = Z=0, socket hangs down Z=-1.80..0.00, posts enter PCB Z=0..+1.55
    p1 = (-3.81, +2.54)
    p2 = (+2.54, +5.08)
    # Main curved black nylon body (Z = -1.80 .. 0.00)
    b1 = cyl(p1[0], p1[1], -1.80, 0.0, 2.35, 2.35, segs=24)
    b2 = cyl(p2[0], p2[1], -1.80, 0.0, 2.35, 2.35, segs=24)
    bridge = m3d.Manifold.extrude(capsule_2d(p1[0], p1[1], p2[0], p2[1], 2.05, segs=18), 1.80).translate([0, 0, -1.80])
    # Two PCB alignment barrels entering PCB holes (Ø3.00mm, Z=0..+1.50) with inner pin cavities
    post1 = cyl(p1[0], p1[1], -0.1, 1.50, 1.48, 1.44, segs=20)
    post2 = cyl(p2[0], p2[1], -0.1, 1.50, 1.48, 1.44, segs=20)
    hole1 = cyl(p1[0], p1[1], -2.0, 1.7, 0.72, 0.72, segs=16)
    hole2 = cyl(p2[0], p2[1], -2.0, 1.7, 0.72, 0.72, segs=16)
    housing = (b1 + b2 + bridge + post1 + post2) - hole1 - hole2

    # Two stepped gold-plated spring-leaf solder wings resting on PCB bottom pads!
    wing1 = box(p1[0] - 4.10, p1[1] - 0.95, -0.45, p1[0] - 1.90, p1[1] + 0.95, 0.0) + \
            box(p1[0] - 2.30, p1[1] - 0.95, -1.30, p1[0] - 1.60, p1[1] + 0.95, -0.10)
    wing2 = box(p2[0] + 1.90, p2[1] - 0.95, -0.45, p2[0] + 4.10, p2[1] + 0.95, 0.0) + \
            box(p2[0] + 1.60, p2[1] - 0.95, -1.30, p2[0] + 2.30, p2[1] + 0.95, -0.10)
    # Inner spring clips peeking inside barrels
    clip1 = box(p1[0] - 0.95, p1[1] - 0.35, -1.4, p1[0] + 0.95, p1[1] + 0.35, 0.4) - hole1
    clip2 = box(p2[0] - 0.95, p2[1] - 0.35, -1.4, p2[0] + 0.95, p2[1] + 0.35, 0.4) - hole2
    metal = wing1 + wing2 + clip1 + clip2

    export_scene_glb([
        ("kailh_body", m3d_to_trimesh(housing, (26, 28, 34, 255), 0.05, 0.45, "kailh_body")),
        ("kailh_contacts", m3d_to_trimesh(metal, (224, 186, 82, 255), 0.90, 0.22, "kailh_gold")),
    ], os.path.join(MOD_DIR, "kailh_1511.glb"))


# ==================== 5. REAL 2U PCB STABILIZER & ESC 12x12x6 SWITCH ====================
def build_stab_and_esc_assets():
    print("\n[5/7] Building real 2u PCB stabilizer & 12x12x6mm Esc switch GLBs...")
    # --- 2u PCB Stabilizer (local coords: switch center=(0,0), PCB top=Z=0, PCB bottom=Z=-1.60) ---
    # Wire side is FRONT (Y = -8.255 large hole side -> wire runs along Y = -10.4mm, clip/screw hole at Y = +6.985)
    housings = None
    stems = None
    screws = None
    for sx in (-11.938, +11.938):
        # Main slotted housing (6.6 x 14.0 x 6.5 mm, front open wire slot at Y=-7..-10)
        h_body = box(sx - 3.3, -9.6, 0.0, sx + 3.3, +4.2, 6.5)
        # Rear stepped tail over small screw/clip hole at Y=+6.985
        h_tail = box(sx - 2.6, +3.5, 0.0, sx + 2.6, +8.6, 2.4)
        # Inner cavity + front wire slot opening
        h_cav = box(sx - 2.1, -10.0, 0.8, sx + 2.1, +2.6, 7.0)
        # Front hook foot plunging into Ø3.99 large hole at Y=-8.255 & hooking under PCB (Z=-1.6..-2.5)
        foot_f = cyl(sx, -8.255, -2.5, 0.2, 1.85, 1.85, segs=18) + box(sx - 1.5, -10.4, -2.5, sx + 1.5, -8.2, -1.6)
        # Rear clip/screw boss plunging into Ø3.05 small hole at Y=+6.985
        foot_b = cyl(sx, +6.985, -1.65, 0.2, 1.45, 1.45, segs=18)
        h_one = (h_body + h_tail - h_cav) + foot_f + foot_b
        housings = h_one if housings is None else (housings + h_one)

        # Inner slider + MX '+' cross stem (rising up to Z=11.0mm)
        slider = box(sx - 1.9, -4.6, 1.2, sx + 1.9, +2.1, 7.4)
        # 2-hole front indicator cutout (teaches users which side faces wire!)
        slider = slider - box(sx - 1.0, -5.0, 1.8, sx + 1.0, -2.0, 3.2) - box(sx - 1.0, -5.0, 4.2, sx + 1.0, -2.0, 5.4)
        cross = box(sx - 2.0, -0.58, 6.8, sx + 2.0, +0.58, 10.6) + box(sx - 0.58, -2.0, 6.8, sx + 0.58, +2.0, 10.6)
        st_one = slider + cross
        stems = st_one if stems is None else (stems + st_one)

        # Bottom M2 gold screw + washer at (sx, +6.985, Z=-1.60..-2.8)
        scr = cyl(sx, +6.985, -2.7, -1.60, 1.9, 1.9, segs=16)
        screws = scr if screws is None else (screws + scr)

    # Bent 2u gold steel wire connecting left & right sliders along front edge (Y=-10.3)
    wire_pts = [
        (-11.938, -2.6, 2.3),
        (-11.938, -10.3, 2.3),
        (+11.938, -10.3, 2.3),
        (+11.938, -2.6, 2.3),
    ]
    wire = sweep_wire_3d(wire_pts, 0.80, segs=12)

    export_scene_glb([
        ("stab_housing", m3d_to_trimesh(housings, (46, 52, 62, 235), 0.08, 0.35, "stab_housing")),
        ("stab_stems", m3d_to_trimesh(stems, (238, 240, 245, 255), 0.04, 0.38, "stab_stems")),
        ("stab_wire", m3d_to_trimesh(wire + screws, (232, 194, 88, 255), 0.92, 0.20, "stab_gold")),
    ], os.path.join(MOD_DIR, "stab_2u.glb"))

    # --- 12x12x6mm 4-Pin Tactile Esc Switch (local coords: PCB top=Z=0, pins protrude down to Z=-2.4) ---
    body = cad.extrude_poly(cad.rounded_rect_pts(-6.0, -6.0, 6.0, 6.0, 0.6, segs=6), 0.0, 3.8)
    cap_plate = cad.extrude_poly(cad.rounded_rect_pts(-5.6, -5.6, 5.6, 5.6, 0.5, segs=6), 3.8, 4.3)
    plunger = cyl(0, 0, 4.2, 5.7, 3.45, 3.35, segs=32) + cyl(0, 0, 5.7, 6.0, 3.35, 3.05, segs=32)
    pins = None
    for dx in (-2.50, 2.50):
        for dy in (-6.25, 6.25):
            # Side shoulder + vertical pin going through PCB (Z=-2.4..+0.8)
            sy = dy - (0.6 if dy > 0 else -0.6)
            p = box(dx - 0.45, min(dy, sy) - 0.35, 0.2, dx + 0.45, max(dy, sy) + 0.35, 0.9) + \
                box(dx - 0.45, dy - 0.25, -2.4, dx + 0.45, dy + 0.25, 0.8)
            pins = p if pins is None else (pins + p)

    export_scene_glb([
        ("esc_body", m3d_to_trimesh(body, (30, 33, 38, 255), 0.06, 0.48, "esc_body")),
        ("esc_plate", m3d_to_trimesh(cap_plate, (198, 204, 212, 255), 0.85, 0.28, "esc_metal")),
        ("esc_plunger", m3d_to_trimesh(plunger, (28, 30, 35, 255), 0.04, 0.40, "esc_plunger")),
        ("esc_pins", m3d_to_trimesh(pins, (212, 218, 224, 255), 0.88, 0.22, "esc_pins")),
    ], os.path.join(MOD_DIR, "esc_switch.glb"))


# ==================== 6. REAL 5-PIN MX SWITCH + SCULPTED KEYCAPS ====================
def build_switch_and_keycap_assets():
    print("\n[6/7] Building real 5-pin MX switch & 4 sculpted keycap GLBs...")
    # --- 5-Pin MX Switch (local coords: plate seat / PCB+5.0mm = Z=0; pins extend down to Z=-3.3, stem top Z=+8.6) ---
    # Wait: let's anchor Z=0 at PCB TOP! Then switch bottom housing sits Z=0.0..5.0, plate sits Z=3.35..4.95,
    # top housing sits Z=5.0..10.6, MX cross stem rises Z=10.6..14.6, pins extend Z=-3.3..0.0!
    bot_h = cad.loft_rounded_rect_layers([
        (0.0,  -6.95, -6.95, 6.95, 6.95, 0.5),
        (3.4,  -6.95, -6.95, 6.95, 6.95, 0.5),
        (3.41, -7.80, -7.80, 7.80, 7.80, 0.6),  # plate-seating lip at Z=3.4..5.0!
        (5.0,  -7.80, -7.80, 7.80, 7.80, 0.6),
    ], segs=6)
    center_post = cyl(0, 0, -3.2, 0.2, 1.92, 1.85, segs=20)
    pin5_l = cyl(-5.08, 0, -2.9, 0.2, 0.80, 0.78, segs=14)
    pin5_r = cyl(+5.08, 0, -2.9, 0.2, 0.80, 0.78, segs=14)
    bot_full = bot_h + center_post + pin5_l + pin5_r

    top_h = cad.loft_rounded_rect_layers([
        (5.0,  -7.50, -7.50, 7.50, 7.50, 0.6),
        (6.4,  -7.35, -7.35, 7.35, 7.35, 0.6),
        (10.6, -5.60, -5.10, 5.60, 5.10, 0.5),
    ], segs=6) - box(-3.0, -2.6, 8.5, 3.0, 2.6, 11.0)

    # 2x brass contact pins aligned with Kailh 1511 sockets (-3.81, +2.54) & (+2.54, +5.08)
    cp1 = box(-3.81 - 0.45, 2.54 - 0.16, -3.25, -3.81 + 0.45, 2.54 + 0.16, 0.2)
    cp2 = box(+2.54 - 0.45, 5.08 - 0.16, -3.25, +2.54 + 0.45, 5.08 + 0.16, 0.2)

    # MX '+' cross stem + collar
    stem_base = box(-2.8, -2.3, 8.8, 2.8, 2.3, 11.2)
    cross = box(-2.05, -0.58, 10.8, 2.05, +0.58, 14.8) + box(-0.58, -2.05, 10.8, +0.58, 2.05, 14.8)
    stem_full = stem_base + cross

    export_scene_glb([
        ("mx_bottom", m3d_to_trimesh(bot_full, (34, 38, 46, 255), 0.05, 0.48, "mx_bottom")),
        ("mx_top", m3d_to_trimesh(top_h, (226, 232, 240, 175), 0.04, 0.22, "mx_top")),
        ("mx_pins", m3d_to_trimesh(cp1 + cp2, (228, 190, 82, 255), 0.92, 0.20, "mx_pins")),
        ("mx_stem", m3d_to_trimesh(stem_full, (232, 68, 68, 255), 0.04, 0.35, "mx_stem")),
    ], os.path.join(MOD_DIR, "mx_switch.glb"))

    # --- Real Sculpted Keycaps (local coords: keycap bottom skirt at Z=0, stem socket Z=1.2..6.6, top at Z=8.8..9.6) ---
    def make_keycap(u_w, convex=False, homing=False):
        bw = u_w * U - 1.00
        bd = 18.05
        tw = bw - 4.40
        td = bd - 4.50
        h = 9.0 if not convex else 8.8
        # Outer tapered shell
        outer = cad.loft_rounded_rect_layers([
            (0.0,     -bw/2, -bd/2, bw/2, bd/2, 1.3),
            (1.2,     -bw/2, -bd/2, bw/2, bd/2, 1.3),
            (h - 1.0, -tw/2 - 0.5, -td/2 - 0.5, tw/2 + 0.5, td/2 + 0.5, 1.6),
            (h,       -tw/2,       -td/2,       tw/2,       td/2,       1.8),
        ], segs=8)
        if convex:
            # Smooth convex thumb dome along Y
            dome = m3d.Manifold.cylinder(bw, 20.0, 20.0, 48).rotate([0, 90, 0]).translate([-bw/2, 0, h - 19.1])
            outer = outer ^ (box(-bw, -bd, -1.0, bw, bd, h + 3.0) ^ dome)
        else:
            # Cylindrical ergonomic finger dish scooped from top!
            dish = m3d.Manifold.cylinder(bw + 4.0, 26.0, 26.0, 48).rotate([0, 90, 0]).translate([-bw/2 - 2.0, 0.4, h + 25.35])
            outer = outer - dish
        # Hollow underside + real MX '+' cross stem socket
        inner = cad.loft_rounded_rect_layers([
            (-0.5,    -(bw/2 - 1.4), -(bd/2 - 1.4), bw/2 - 1.4, bd/2 - 1.4, 0.8),
            (h - 1.8, -(tw/2 - 1.0), -(td/2 - 1.0), tw/2 - 1.0, td/2 - 1.0, 0.8),
        ], segs=6)
        cap = outer - inner
        # Center MX stem post + optional stab posts
        post_xs = [0.0] + ([-11.938, 11.938] if u_w >= 2.0 else [])
        for px in post_xs:
            p = cyl(px, 0.0, 0.4, h - 1.2, 2.75, 2.75, segs=20)
            cross_cut = box(px - 2.15, -0.65, -0.2, px + 2.15, 0.65, 5.2) + \
                        box(px - 0.65, -2.15, -0.2, px + 0.65, 2.15, 5.2)
            cap = cap + (p - cross_cut)
        if homing:
            bar = m3d.Manifold.extrude(capsule_2d(-2.2, -3.2, 2.2, -3.2, 0.38, segs=10), 0.55).translate([0, 0, h - 0.85])
            cap = cap + bar
        return cap

    export_scene_glb([("keycap", m3d_to_trimesh(make_keycap(1.0), (234, 238, 244, 255), 0.03, 0.44, "keycap"))],
                     os.path.join(MOD_DIR, "keycap_1u.glb"))
    export_scene_glb([("keycap", m3d_to_trimesh(make_keycap(1.0, homing=True), (234, 238, 244, 255), 0.03, 0.44, "keycap"))],
                     os.path.join(MOD_DIR, "keycap_1u_homing.glb"))
    export_scene_glb([("keycap", m3d_to_trimesh(make_keycap(2.25), (56, 68, 86, 255), 0.03, 0.44, "keycap"))],
                     os.path.join(MOD_DIR, "keycap_225u.glb"))
    export_scene_glb([("keycap", m3d_to_trimesh(make_keycap(2.75, convex=True), (48, 132, 218, 255), 0.03, 0.42, "keycap"))],
                     os.path.join(MOD_DIR, "keycap_275u_convex.glb"))


# ==================== 7. HARDWARE: M2 SCREW, 1-JIAO COIN, SILICONE FOOT ====================
def build_hardware_assets():
    print("\n[7/7] Building M2x6 washer screw, 1-jiao coin & Ø15x2mm silicone foot GLBs...")
    # M2x6 black-oxide washer-head Phillips screw (Z=0 = underside of flange resting on PCB top)
    shank = cyl(0, 0, -5.8, 0.1, 0.96, 0.96, segs=16)
    washer = cyl(0, 0, 0.0, 0.45, 2.45, 2.45, segs=24)
    head = cyl(0, 0, 0.40, 1.55, 1.85, 1.55, segs=24)
    ph = box(-1.15, -0.32, 0.85, 1.15, 0.32, 1.8) + box(-0.32, -1.15, 0.85, 0.32, 1.15, 1.8)
    screw = shank + washer + head - ph
    export_scene_glb([("screw_m2", m3d_to_trimesh(screw, (32, 36, 44, 255), 0.78, 0.32, "screw_m2"))],
                     os.path.join(MOD_DIR, "screw_m2.glb"))

    # Chinese 1-Jiao stainless steel coin (Ø19.0 x 1.67mm with raised rim)
    c_body = cyl(0, 0, 0.0, 1.67, 9.50, 9.50, segs=36)
    c_dish_t = cyl(0, 0, 1.48, 1.80, 8.60, 8.60, segs=32)
    c_dish_b = cyl(0, 0, -0.15, 0.19, 8.60, 8.60, segs=32)
    coin = c_body - c_dish_t - c_dish_b
    export_scene_glb([("coin_1jiao", m3d_to_trimesh(coin, (206, 212, 220, 255), 0.90, 0.25, "coin"))],
                     os.path.join(MOD_DIR, "coin_1jiao.glb"))

    # Ø15.0 x 2.0mm beveled flat black 3M silicone foot pad (Z=0 = adhesive top sitting at Z=1.0 recess ceiling, hangs to Z=-2.0)
    pad = cyl(0, 0, -1.70, 0.0, 7.50, 7.50, segs=32) + cyl(0, 0, -2.00, -1.70, 7.15, 7.50, segs=32)
    export_scene_glb([("foot_pad", m3d_to_trimesh(pad, (24, 27, 33, 255), 0.02, 0.78, "silicone"))],
                     os.path.join(MOD_DIR, "foot_pad.glb"))


if __name__ == "__main__":
    print("=== Building In Falsus 6K+Esc v2 Real 3D Asset Suite ===")
    build_enclosure_assets()
    build_rp2040_asset()
    build_pcb_assets()
    build_kailh_asset()
    build_stab_and_esc_assets()
    build_switch_and_keycap_assets()
    build_hardware_assets()
    print("\nAll 3D GLB/STL/PNG assets built successfully in web/public/!")
