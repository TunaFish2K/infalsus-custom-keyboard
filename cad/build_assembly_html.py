#!/usr/bin/env python3
"""Generate standalone interactive 3D Assembly Guide HTML embedding Palm-Rest, Mini-Slope, and Compact STL meshes."""
import base64
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
STL_DIR = os.environ.get("STL_OUT_DIR", os.path.join(REPO_ROOT, "dist", "stl"))
PREVIEW_DIR = os.path.join(REPO_ROOT, "docs", "preview")
os.makedirs(PREVIEW_DIR, exist_ok=True)

def _b64(fn):
    with open(os.path.join(STL_DIR, fn), "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")

B64_BOTTOM_COMPACT   = _b64("case_bottom_0deg_fdm_flat.stl")
B64_BOTTOM_PALM      = _b64("case_bottom_palmrest.stl")
B64_BOTTOM_MINISLOPE = _b64("case_bottom_mini_slope.stl")
B64_PLATE            = _b64("plate_1.6mm_pla.stl")
B64_TOP_COMPACT      = _b64("top_cover_pla.stl")
B64_TOP_PALM         = _b64("top_cover_palmrest.stl")
B64_TOP_MINISLOPE    = _b64("top_cover_mini_slope.stl")
B64_PALM_SLOPE_LID   = _b64("palm_slope_lid.stl")

HTML = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />
<title>In Falsus 6K+Esc — 完整外壳 & 3D 交互组装说明书</title>
<style>
  :root {{
    --panel: rgba(16, 20, 28, 0.90);
    --border: rgba(255, 255, 255, 0.12);
    --text: #eef2f7;
    --muted: #98a4b7;
    --accent: #58a6ff;
    --green: #3fb950;
    --orange: #ff7b54;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }}
  html, body {{
    width: 100%; height: 100%; overflow: hidden;
    background: radial-gradient(circle at 58% 45%, #20293a 0%, #0c0f15 78%);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
    user-select: none;
  }}
  .stage {{ position: fixed; inset: 0; width: 100%; height: 100%; }}
  #gl, #ov {{ position: absolute; inset: 0; width: 100%; height: 100%; display: block; }}
  #gl {{ touch-action: none; cursor: grab; }}
  #gl:active {{ cursor: grabbing; }}
  #ov {{ pointer-events: none; }}

  .hud {{
    position: fixed; top: 14px; left: 14px; width: 330px; max-height: calc(100vh - 28px); overflow-y: auto;
    background: var(--panel); border: 1px solid var(--border);
    border-radius: 14px; padding: 15px; backdrop-filter: blur(12px);
    box-shadow: 0 14px 40px rgba(0,0,0,0.48);
  }}
  .title {{ font-size: 15.5px; font-weight: 700; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
  .badge {{
    font-size: 11px; padding: 2px 7px; border-radius: 999px;
    background: rgba(63,185,80,0.18); color: #7ee787; border: 1px solid rgba(63,185,80,0.4);
  }}
  .sub {{ font-size: 11.5px; color: var(--muted); margin-top: 4px; line-height: 1.45; }}

  .sec {{ margin-top: 12px; padding-top: 11px; border-top: 1px solid var(--border); }}
  .lbl {{ font-size: 11px; font-weight: 600; color: var(--muted); letter-spacing: 0.4px; margin-bottom: 7px; display: flex; justify-content: space-between; align-items: center; }}

  .steps {{ display: flex; flex-direction: column; gap: 5px; }}
  .step-btn {{
    display: flex; align-items: center; gap: 8px; width: 100%;
    background: rgba(255,255,255,0.04); border: 1px solid var(--border); color: var(--muted);
    border-radius: 8px; padding: 6.5px 9px; font-size: 12px; cursor: pointer; text-align: left;
    transition: all 0.14s;
  }}
  .step-btn:hover {{ background: rgba(255,255,255,0.09); color: var(--text); }}
  .step-btn.active {{
    background: rgba(88,166,255,0.18); border-color: var(--accent); color: #fff; font-weight: 600;
  }}
  .step-btn.done {{ color: #c7d4e6; border-color: rgba(63,185,80,0.32); }}
  .num {{
    width: 19px; height: 19px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center;
    font-size: 11px; font-weight: 700; flex-shrink: 0;
    background: rgba(255,255,255,0.10); color: var(--text);
  }}
  .step-btn.active .num {{ background: var(--accent); color: #09111c; }}
  .step-btn.done .num {{ background: rgba(63,185,80,0.28); color: #7ee787; }}

  .desc-card {{
    margin-top: 8px; padding: 9px 10px; border-radius: 9px; font-size: 11.8px; line-height: 1.5;
    background: rgba(88,166,255,0.10); border: 1px solid rgba(88,166,255,0.30); color: #dbeafe;
  }}
  .desc-card strong {{ color: #fff; }}

  .row2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }}
  .row3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 6px; }}
  .btn {{
    background: rgba(255,255,255,0.05); border: 1px solid var(--border); color: var(--text);
    border-radius: 8px; padding: 6.5px 8px; font-size: 11.5px; cursor: pointer; text-align: center;
    transition: all 0.14s;
  }}
  .btn:hover {{ background: rgba(255,255,255,0.11); }}
  .btn.active {{ background: rgba(88,166,255,0.22); border-color: var(--accent); color: #fff; }}
  .btn.play {{ background: rgba(63,185,80,0.18); border-color: rgba(63,185,80,0.5); color: #9be9a8; font-weight: 600; }}

  .slider-row {{ display: flex; align-items: center; gap: 8px; }}
  .slider-row input {{ flex: 1; accent-color: var(--accent); cursor: pointer; height: 28px; }}
  .sval {{ font-size: 12px; color: var(--accent); width: 38px; text-align: right; font-variant-numeric: tabular-nums; }}

  .bottom-bar {{
    position: fixed; bottom: 14px; right: 14px;
    background: var(--panel); border: 1px solid var(--border);
    border-radius: 10px; padding: 8px 13px; font-size: 11.5px; color: var(--muted);
  }}
  .bottom-bar strong {{ color: var(--text); }}
  .mobile-footer {{
    display: none; margin-top: 12px; padding: 10px 11px; border-radius: 9px;
    background: rgba(255,255,255,0.04); border: 1px solid var(--border);
    font-size: 11.5px; line-height: 1.5; color: var(--muted);
  }}
  .mobile-footer strong {{ color: var(--text); }}
  .gesture-tip {{
    display: none; font-size: 11px; color: var(--muted); text-align: center;
    padding: 5px 10px; background: rgba(12, 16, 24, 0.92);
    border-top: 1px solid var(--border); border-bottom: 1px solid var(--border);
    flex-shrink: 0;
  }}

  /* ===================== MOBILE RESPONSIVE (NO FLOATING TABS / STACKED VIEWPORT) ===================== */
  @media (max-width: 820px) {{
    html, body {{
      height: 100dvh; display: flex; flex-direction: column; overflow: hidden;
      background: #0c0f15;
    }}
    .stage {{
      position: relative; inset: auto;
      width: 100%; height: 46dvh; min-height: 250px; max-height: 430px;
      flex-shrink: 0;
      background: radial-gradient(circle at 50% 48%, #20293a 0%, #0c0f15 82%);
    }}
    .gesture-tip {{ display: block; }}
    .hud {{
      position: static; top: auto; left: auto;
      width: 100%; max-height: none; flex: 1; min-height: 0;
      overflow-y: auto; -webkit-overflow-scrolling: touch;
      border-radius: 0; border: none; box-shadow: none;
      backdrop-filter: none; background: #10141c;
      padding: 13px 14px calc(22px + env(safe-area-inset-bottom, 0px));
    }}
    .title {{ font-size: 16px; }}
    .sub {{ font-size: 12px; }}
    .lbl {{ font-size: 12px; }}
    .btn {{ padding: 9.5px 8px; font-size: 12.5px; border-radius: 9px; }}
    .step-btn {{ padding: 9px 10px; font-size: 12.8px; border-radius: 9px; }}
    .num {{ width: 22px; height: 22px; font-size: 11.5px; }}
    .desc-card {{ font-size: 12.5px; padding: 10px 11px; }}
    .bottom-bar {{ display: none; }}
    .mobile-footer {{ display: block; }}
  }}
</style>
</head>
<body>
<div class="stage" id="stage">
  <canvas id="gl"></canvas>
  <canvas id="ov"></canvas>
</div>
<div class="gesture-tip">单指拖动旋转 · 双指捏合缩放 / 平移 · 下方滑动切换步骤</div>

<div class="hud">
  <div class="title">CNC 完整外壳 & 3D 组装图 <span class="badge" id="edBadge">3件套0支撑</span></div>
  <div class="sub" id="edSub">外寸 148.5 × 135.0 × 17.5 mm · 0° 一体无缝磨砂上盖 + 12.9mm 均匀大平配重仓 + 6 组内藏卡扣</div>

  <div class="sec">
    <div class="lbl">外壳版本切换（主板 & 6支柱定位板 100% 通用）</div>
    <div class="row3" id="edBtns">
      <button class="btn active" data-ed="palm">一体掌托</button>
      <button class="btn" data-ed="minislope">16.5° 小掌托</button>
      <button class="btn" data-ed="compact">紧凑无托</button>
    </div>
  </div>

  <div class="sec">
    <div class="lbl"><span>分步组装演示（点击单步查看）</span><span id="stepBadge">7 / 7</span></div>
    <div class="steps" id="stepList"></div>
    <div class="desc-card" id="stepDesc"></div>
    <div class="row2" style="margin-top:8px;">
      <button class="btn play" id="btnPlay">▶ 自动播放组装</button>
      <button class="btn" id="btnExplodeToggle">一键全爆炸图</button>
    </div>
  </div>

  <div class="sec">
    <div class="lbl"><span>爆炸间距调节</span><span class="sval" id="exVal">0%</span></div>
    <div class="slider-row">
      <input type="range" id="exRange" min="0" max="100" value="0" />
    </div>
  </div>

  <div class="sec">
    <div class="lbl">撞色外壳配色预览</div>
    <div class="row2" id="themeBtns">
      <button class="btn active" data-theme="0">黑底 + 太空灰顶</button>
      <button class="btn" data-theme="1">全哑光黑</button>
      <button class="btn" data-theme="2">黑底 + 象牙白顶</button>
      <button class="btn" data-theme="3">深蓝底 + 灰白顶</button>
    </div>
  </div>

  <div class="sec">
    <div class="lbl">视角与标注</div>
    <div class="row3">
      <button class="btn active" id="vIso">3D 斜视</button>
      <button class="btn" id="vTop">正俯视</button>
      <button class="btn" id="vUsb">看 USB 口</button>
    </div>
    <div class="row2" style="margin-top:6px;">
      <button class="btn active" id="bLabels">零件标注</button>
      <button class="btn" id="bXray">半透天花板</button>
    </div>
  </div>

  <div class="mobile-footer" id="mobileFooter">
    <strong>3 件套掌托一体版总量：</strong>掌托底壳 91g + 6支柱定位板 14g + 一体无缝上盖 57g ≈ <strong>162g PETG（全 0 支撑 · X1C 2 盘）</strong>
  </div>
</div>

<div class="bottom-bar" id="bottomBar">
  <strong>3 件套掌托一体版总量：</strong>掌托底壳 91g + 6支柱定位板 14g + 一体无缝上盖 57g ≈ <strong>162g PETG（全 0 支撑 · X1C 2 盘）</strong> · 左键旋转 / 滚轮缩放
</div>

<script>
(() => {{
  const STL_B64 = {{
    bottomCompact:   "{B64_BOTTOM_COMPACT}",
    bottomPalm:      "{B64_BOTTOM_PALM}",
    bottomMiniSlope: "{B64_BOTTOM_MINISLOPE}",
    plate:           "{B64_PLATE}",
    topCompact:      "{B64_TOP_COMPACT}",
    topPalm:         "{B64_TOP_PALM}",
    topMiniSlope:    "{B64_TOP_MINISLOPE}",
    palmSlopeLid:    "{B64_PALM_SLOPE_LID}",
  }};

  const stageEl  = document.getElementById("stage");
  const glCanvas = document.getElementById("gl");
  const ovCanvas = document.getElementById("ov");
  const ctx2d = ovCanvas.getContext("2d");
  const gl = glCanvas.getContext("webgl", {{ antialias: true, alpha: true, preserveDrawingBuffer: true }});
  const isMobile = () => window.innerWidth <= 820;
  function camScale() {{
    const r = stageEl.getBoundingClientRect();
    const asp = Math.max(0.55, (r.width || window.innerWidth) / Math.max(1, r.height || window.innerHeight));
    return asp < 1.35 ? Math.min(1.48, 1.35 / asp) : 1.0;
  }}
  function defPanX(desktopX = -26) {{ return isMobile() ? 0 : desktopX; }}

  const U = 19.05;
  const CX = 66.75, CY = -36.0;
  function cadToGL(x, y_up, z_up) {{ return [x - CX, z_up, -(y_up - CY)]; }}

  // ===================== SHADERS =====================
  const vs = `
    attribute vec3 aPos; attribute vec3 aNorm; attribute vec4 aCol;
    uniform mat4 uMVP; uniform vec3 uOff;
    varying vec3 vN; varying vec4 vC; varying vec3 vP;
    void main() {{
      vec3 p = aPos + uOff; vP = p; vN = aNorm; vC = aCol;
      gl_Position = uMVP * vec4(p, 1.0);
    }}
  `;
  const fs = `
    precision mediump float;
    varying vec3 vN; varying vec4 vC; varying vec3 vP;
    uniform vec3 uTint; uniform float uUseTint; uniform float uAlpha; uniform vec3 uEye;
    void main() {{
      vec3 N = normalize(vN);
      vec3 L1 = normalize(vec3(0.45, 0.85, 0.55));
      vec3 L2 = normalize(vec3(-0.7, 0.40, -0.55));
      vec3 L3 = normalize(vec3(0.1, -0.65, 0.45));
      float d1 = max(dot(N, L1), 0.0);
      float d2 = max(dot(N, L2), 0.0);
      float d3 = max(dot(N, L3), 0.0);
      vec3 V = normalize(uEye - vP);
      vec3 H = normalize(L1 + V);
      float spec = pow(max(dot(N, H), 0.0), 32.0) * 0.16;
      vec3 base = mix(vC.rgb, uTint, uUseTint);
      float ao = 0.78 + 0.22 * clamp(N.y * 0.5 + 0.5, 0.0, 1.0);
      vec3 lit = base * (0.32 * ao + 0.62 * d1 + 0.24 * d2 + 0.12 * d3) + vec3(spec);
      gl_FragColor = vec4(lit, vC.a * uAlpha);
    }}
  `;
  const lvs = `attribute vec3 aPos; uniform mat4 uMVP; uniform vec3 uOff; void main() {{ gl_Position = uMVP * vec4(aPos + uOff, 1.0); }}`;
  const lfs = `precision mediump float; uniform vec4 uCol; void main() {{ gl_FragColor = uCol; }}`;

  function comp(t, s) {{ const sh = gl.createShader(t); gl.shaderSource(sh, s); gl.compileShader(sh); return sh; }}
  function mkP(v, f) {{ const p = gl.createProgram(); gl.attachShader(p, comp(gl.VERTEX_SHADER, v)); gl.attachShader(p, comp(gl.FRAGMENT_SHADER, f)); gl.linkProgram(p); return p; }}
  const prog = mkP(vs, fs), lprog = mkP(lvs, lfs);

  function mul4(a, b) {{
    const o = new Float32Array(16);
    for (let c=0;c<4;c++) for (let r=0;r<4;r++) o[c*4+r] = a[r]*b[c*4] + a[4+r]*b[c*4+1] + a[8+r]*b[c*4+2] + a[12+r]*b[c*4+3];
    return o;
  }}
  function persp(fov, asp, n, f) {{
    const k = 1/Math.tan(fov/2), nf = 1/(n-f);
    return new Float32Array([k/asp,0,0,0, 0,k,0,0, 0,0,(f+n)*nf,-1, 0,0,2*f*n*nf,0]);
  }}
  function lookAt(e, t, u) {{
    let zx=e[0]-t[0], zy=e[1]-t[1], zz=e[2]-t[2], l=Math.hypot(zx,zy,zz)||1; zx/=l; zy/=l; zz/=l;
    let xx=u[1]*zz-u[2]*zy, xy=u[2]*zx-u[0]*zz, xz=u[0]*zy-u[1]*zx; l=Math.hypot(xx,xy,xz)||1; xx/=l; xy/=l; xz/=l;
    let yx=zy*xz-zz*xy, yy=zz*xx-zx*xz, yz=zx*xy-zy*xx;
    return new Float32Array([xx,yx,zx,0, xy,yy,zy,0, xz,yz,zz,0, -(xx*e[0]+xy*e[1]+xz*e[2]), -(yx*e[0]+yy*e[1]+yz*e[2]), -(zx*e[0]+zy*e[1]+zz*e[2]), 1]);
  }}
  function projPt(p, vp, w, h) {{
    const x=p[0], y=p[1], z=p[2];
    const cx=vp[0]*x+vp[4]*y+vp[8]*z+vp[12], cy=vp[1]*x+vp[5]*y+vp[9]*z+vp[13], cw=vp[3]*x+vp[7]*y+vp[11]*z+vp[15];
    if (cw <= 0.01) return null;
    return [(cx/cw*0.5+0.5)*w, (1-(cy/cw*0.5+0.5))*h];
  }}

  // ===================== STL PARSER =====================
  const MINI_THETA = 16.5 * Math.PI / 180;
  const MINI_CA = Math.cos(MINI_THETA), MINI_SA = Math.sin(MINI_THETA);
  const MINI_Y_CREST = -58.00, MINI_Z_CREST = 16.75;

  function parseSTL(b64, zShift = 0, mode = "raw") {{
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const dv = new DataView(bytes.buffer);
    const n = dv.getUint32(80, true);
    const pos = new Float32Array(n * 9);
    const norm = new Float32Array(n * 9);
    const col = new Float32Array(n * 12);
    let po = 0, co = 0;
    for (let i = 0; i < n; i++) {{
      const b = 84 + i * 50;
      let nx = dv.getFloat32(b, true), ny = dv.getFloat32(b+4, true), nz = dv.getFloat32(b+8, true);
      if (mode === "top" || mode === "topPalm" || mode === "topMiniSlope" || mode === "plate") {{
        ny = -ny; nz = -nz;
      }} else if (mode === "palmSlopeLid") {{
        const tny = -MINI_CA * ny + MINI_SA * nz;
        const tnz = -MINI_SA * ny - MINI_CA * nz;
        ny = tny; nz = tnz;
      }}
      const gnx = nx, gny = nz, gnz = -ny;
      for (let k = 0; k < 3; k++) {{
        let vx = dv.getFloat32(b+12+k*12, true);
        let vy = dv.getFloat32(b+16+k*12, true);
        let vz = dv.getFloat32(b+20+k*12, true);
        if (mode === "top" || mode === "topMiniSlope") {{
          vy = -37.50 - vy;
          vz = 17.50 - vz;
        }} else if (mode === "topPalm") {{
          vy = -95.00 - vy;
          vz = 17.50 - vz;
        }} else if (mode === "palmSlopeLid") {{
          const tvy = -MINI_CA * vy + MINI_SA * vz + MINI_Y_CREST;
          const tvz = -MINI_SA * vy - MINI_CA * vz + MINI_Z_CREST;
          vy = tvy; vz = tvz;
        }} else if (mode === "plate") {{
          vy = -36.00 - vy;
          vz = 14.10 - vz;
        }}
        vz += zShift;
        const g = cadToGL(vx, vy, vz);
        pos[po] = g[0]; pos[po+1] = g[1]; pos[po+2] = g[2];
        norm[po] = gnx; norm[po+1] = gny; norm[po+2] = gnz;
        po += 3;
        col[co] = 0.5; col[co+1] = 0.5; col[co+2] = 0.5; col[co+3] = 1.0;
        co += 4;
      }}
    }}
    const mk = (a) => {{ const bf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, bf); gl.bufferData(gl.ARRAY_BUFFER, a, gl.STATIC_DRAW); return bf; }};
    return {{ posBuf: mk(pos), normBuf: mk(norm), colBuf: mk(col), count: n * 3 }};
  }}

  // ===================== PROCEDURAL MESH BUILDER =====================
  class MB {{
    constructor() {{ this.p=[]; this.n=[]; this.c=[]; }}
    tri(a,b,c,col) {{
      const ux=b[0]-a[0], uy=b[1]-a[1], uz=b[2]-a[2], vx=c[0]-a[0], vy=c[1]-a[1], vz=c[2]-a[2];
      let nx=uy*vz-uz*vy, ny=uz*vx-ux*vz, nz=ux*vy-uy*vx, l=Math.hypot(nx,ny,nz)||1;
      nx/=l; ny/=l; nz/=l;
      for (const pt of [a,b,c]) {{ this.p.push(pt[0],pt[1],pt[2]); this.n.push(nx,ny,nz); this.c.push(col[0],col[1],col[2],col[3]??1); }}
    }}
    quad(a,b,c,d,col) {{ this.tri(a,b,c,col); this.tri(a,c,d,col); }}
    box(x0,x1,y0,y1,z0,z1,col) {{
      // CAD coords: y0 < y1 (y_up increases away from user)
      const p000=cadToGL(x0,y0,z0), p100=cadToGL(x1,y0,z0), p110=cadToGL(x1,y1,z0), p010=cadToGL(x0,y1,z0);
      const p001=cadToGL(x0,y0,z1), p101=cadToGL(x1,y0,z1), p111=cadToGL(x1,y1,z1), p011=cadToGL(x0,y1,z1);
      this.quad(p001,p101,p111,p011,col); // top +z
      this.quad(p000,p010,p110,p100,col); // bot -z
      this.quad(p000,p100,p101,p001,col); // front (-y_up, towards user)
      this.quad(p110,p010,p011,p111,col); // back (+y_up)
      this.quad(p010,p000,p001,p011,col); // left -x
      this.quad(p100,p110,p111,p101,col); // right +x
    }}
    cylZ(cx,cy,z0,z1,r,col,segs=16) {{
      const c0=cadToGL(cx,cy,z0), c1=cadToGL(cx,cy,z1);
      for (let i=0;i<segs;i++) {{
        const a0=i/segs*Math.PI*2, a1=(i+1)/segs*Math.PI*2;
        const p00=cadToGL(cx+Math.cos(a0)*r, cy+Math.sin(a0)*r, z0);
        const p10=cadToGL(cx+Math.cos(a1)*r, cy+Math.sin(a1)*r, z0);
        const p01=cadToGL(cx+Math.cos(a0)*r, cy+Math.sin(a0)*r, z1);
        const p11=cadToGL(cx+Math.cos(a1)*r, cy+Math.sin(a1)*r, z1);
        this.quad(p00,p10,p11,p01,col);
        this.tri(c0,p10,p00,col);
        this.tri(c1,p01,p11,col);
      }}
    }}
    keycap(cx, cy, uW, prof, col, homing) {{
      const bw = uW*U - 0.9, bd = U - 0.9, tw = bw - 4.4, td = bd - 4.6, zBot = 17.8;
      let zBack = 25.0, zFront = 24.4;
      if (prof === "R4") {{ zBack = 25.5; zFront = 26.5; }}
      if (prof === "CONVEX") {{ zBack = 24.6; zFront = 24.6; }}
      const bx0=cx-bw/2, bx1=cx+bw/2, by0=cy-bd/2, by1=cy+bd/2; // by0 front, by1 back
      const tx0=cx-tw/2, tx1=cx+tw/2, ty0=cy-td/2+0.4, ty1=cy+td/2+0.4;
      const b00=cadToGL(bx0,by0,zBot), b10=cadToGL(bx1,by0,zBot), b11=cadToGL(bx1,by1,zBot), b01=cadToGL(bx0,by1,zBot);
      if (prof === "CONVEX") {{
        const segs = 8, arch = 1.65;
        const L=[], R=[];
        for (let i=0;i<=segs;i++) {{
          const t=i/segs, y=ty0+(ty1-ty0)*t, z=zBack+Math.sin(t*Math.PI)*arch;
          L.push(cadToGL(tx0,y,z)); R.push(cadToGL(tx1,y,z));
        }}
        for (let i=0;i<segs;i++) this.quad(L[i], R[i], R[i+1], L[i+1], col);
        this.quad(b00,b10,R[0],L[0],col);
        this.quad(b11,b01,L[segs],R[segs],col);
        for (let i=0;i<segs;i++) {{
          const yA=by0+(by1-by0)*(i/segs), yB=by0+(by1-by0)*((i+1)/segs);
          this.quad(cadToGL(bx0,yB,zBot), cadToGL(bx0,yA,zBot), L[i], L[i+1], col);
          this.quad(cadToGL(bx1,yA,zBot), cadToGL(bx1,yB,zBot), R[i+1], R[i], col);
        }}
        this.quad(b00,b01,b11,b10,col);
      }} else {{
        const t00=cadToGL(tx0,ty0,zFront), t10=cadToGL(tx1,ty0,zFront), t11=cadToGL(tx1,ty1,zBack), t01=cadToGL(tx0,ty1,zBack);
        this.quad(t00,t10,t11,t01,col);
        this.quad(b00,b10,t10,t00,col);
        this.quad(b11,b01,t01,t11,col);
        this.quad(b01,b00,t00,t01,col);
        this.quad(b10,b11,t11,t10,col);
        this.quad(b00,b01,b11,b10,col);
        if (homing) this.box(cx-2.2, cx+2.2, cy-3.2, cy-2.4, zFront-0.1, zFront+0.55, [1.0, 0.78, 0.35, 1]);
      }}
    }}
    build() {{
      const mk = (a) => {{ const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(a), gl.STATIC_DRAW); return b; }};
      return {{ posBuf: mk(this.p), normBuf: mk(this.n), colBuf: mk(this.c), count: this.p.length / 3 }};
    }}
  }}

  // ===================== EXACT FROZEN KEY & MOUNT COORDS (CAD Y_up) =====================
  const KEYS = [
    {{ name: "LShift", cx: 1.125*U, cy: -1.0*U, w: 2.25, prof: "R4",     stab: true,  col: [0.22,0.28,0.38,1] }},
    {{ name: "A",      cx: 2.250*U, cy:  0.0*U, w: 1.00, prof: "R3",     stab: false, col: [0.87,0.90,0.94,1] }},
    {{ name: "S",      cx: 3.250*U, cy:  0.0*U, w: 1.00, prof: "R3",     stab: false, col: [0.87,0.90,0.94,1] }},
    {{ name: "D",      cx: 4.250*U, cy:  0.0*U, w: 1.00, prof: "R3",     stab: false, col: [0.87,0.90,0.94,1] }},
    {{ name: "F",      cx: 5.250*U, cy:  0.0*U, w: 1.00, prof: "R3",     stab: false, col: [0.87,0.90,0.94,1], homing: true }},
    {{ name: "Space",  cx: 5.625*U, cy: -2.0*U, w: 2.75, prof: "CONVEX", stab: true,  col: [0.20,0.52,0.88,1] }},
  ];
  const MOUNTS = [[4.5,-5.0],[4.5,-45.5],[68.0,-47.0],[130.0,-19.05],[130.0,8.0]];

  // Real STL meshes (Palm-Rest, 16.5-deg Dual-PEI Mini-Slope & Compact kits!)
  const stlBottomCompact   = parseSTL(STL_B64.bottomCompact,   0.0, "raw");
  const stlBottomPalm      = parseSTL(STL_B64.bottomPalm,      0.0, "raw");
  const stlBottomMiniSlope = parseSTL(STL_B64.bottomMiniSlope, 0.0, "raw");
  const stlPlate           = parseSTL(STL_B64.plate,           0.0, "plate");
  const stlTopCompact      = parseSTL(STL_B64.topCompact,      0.0, "top");
  const stlTopPalm         = parseSTL(STL_B64.topPalm,         0.0, "topPalm");
  const stlTopMiniSlope    = parseSTL(STL_B64.topMiniSlope,    0.0, "topMiniSlope");
  const stlPalmSlopeLid    = parseSTL(STL_B64.palmSlopeLid,    0.0, "palmSlopeLid");

  // Part A: 6x Ø15x2.0mm Die-Cut Round Silicone Foot Pads seated inside 1.0mm bottom recesses (0 exposed glue!)
  const padCM = new MB();
  for (const [fx, fy] of [[6,9],[66.75,9],[116,9],[19,-46.5],[85,-46.5],[127,-46.5]]) {{
    padCM.cylZ(fx, fy, -1.0, 1.0, 7.5, [0.10, 0.13, 0.18, 1], 24);
  }}
  const meshPadCompact = padCM.build();

  const padPM = new MB();
  for (const [fx, fy] of [[6,9],[66.75,9],[116,9],[6,-103],[66.75,-103],[127,-103]]) {{
    padPM.cylZ(fx, fy, -1.0, 1.0, 7.5, [0.10, 0.13, 0.18, 1], 24);
  }}
  const meshPadPalm = padPM.build();

  const padMM = new MB();
  for (const [fx, fy] of [[6,9],[66.75,9],[116,9],[16,-83],[66.75,-83],[117.5,-83]]) {{
    padMM.cylZ(fx, fy, -1.0, 1.0, 7.5, [0.10, 0.13, 0.18, 1], 24);
  }}
  const meshPadMiniSlope = padMM.build();

  // Part W: Giant Open Counterweight Vault Demo Pack (2 rows x 6 stacks x 7x 1-jiao stainless steel coins = 84 coins ≈ 269g!)
  const wtM = new MB();
  for (let row = 0; row < 2; row++) {{
    const cy = row === 0 ? -74.5 : -96.5;
    for (let i = 0; i < 6; i++) {{
      const cx = 12.0 + i * 22.0;
      wtM.cylZ(cx, cy, 2.45, 2.45 + 11.7, 9.5, [0.78, 0.81, 0.86, 1], 24);
      wtM.cylZ(cx, cy, 2.45 + 11.7, 2.45 + 11.95, 8.6, [0.88, 0.90, 0.94, 1], 24);
    }}
  }}
  const meshWeights = wtM.build();

  // Part W2: Optional Mini-Slope Counterweight Demo Pack (1 row x 6 stacks x 3x 1-jiao coins ≈ 58g, or 4mm car wheel weights!)
  const wtMiniM = new MB();
  for (let i = 0; i < 6; i++) {{
    const cx = 12.0 + i * 22.0;
    wtMiniM.cylZ(cx, -72.0, 2.45, 2.45 + 5.01, 9.5, [0.78, 0.81, 0.86, 1], 24);
    wtMiniM.cylZ(cx, -72.0, 2.45 + 5.01, 2.45 + 5.20, 8.6, [0.88, 0.90, 0.94, 1], 24);
  }}
  const meshWeightsMini = wtMiniM.build();

  // Part B: Soldered PCB + RP2040-Zero + Kailh 1511 Hotswap + 12x12x6 Esc + Owlab V3 Stabs
  const pcbM = new MB();
  pcbM.box(-3.0, 136.5, -51.0, 15.0, 7.5, 9.1, [0.08, 0.32, 0.52, 1]); // sleek blue JLC PCB!
  // RP2040-Zero (X: 13.5..31.5, Y_up: -8.5..15.0)
  pcbM.box(13.5, 31.5, -8.5, 15.0, 9.1, 10.7, [0.09, 0.22, 0.42, 1]);
  pcbM.box(19.0, 26.0, -2.5, 4.5, 10.7, 11.4, [0.12, 0.13, 0.16, 1]);
  // USB-C port metal shell
  pcbM.box(18.0, 27.0, 9.0, 16.2, 9.4, 12.6, [0.80, 0.84, 0.88, 1]);
  // BOOT (left: 18.0,-1.8) & RESET (right: 27.0,-1.8) tactile buttons + center WS2812 RGB LED (exact Waveshare STEP)
  pcbM.box(16.2, 19.8, -3.5, -0.1, 10.7, 11.7, [0.75, 0.77, 0.80, 1]);
  pcbM.cylZ(18.0, -1.8, 11.7, 12.3, 1.45, [0.95, 0.94, 0.90, 1], 14);
  pcbM.box(25.2, 28.8, -3.5, -0.1, 10.7, 11.7, [0.75, 0.77, 0.80, 1]);
  pcbM.cylZ(27.0, -1.8, 11.7, 12.3, 1.45, [0.95, 0.94, 0.90, 1], 14);
  pcbM.box(21.7, 23.3, -2.1, -0.5, 10.7, 11.3, [0.92, 0.95, 0.85, 1]);
  // 12x12x6mm Esc switch at (4.5, +6.0)
  pcbM.box(-1.5, 10.5, 0.0, 12.0, 9.1, 13.3, [0.18, 0.20, 0.24, 1]);
  pcbM.cylZ(4.5, 6.0, 13.3, 15.1, 3.4, [0.96, 0.40, 0.28, 1]);
  // 6x Kailh 1511 hotswap sockets underneath PCB (Z = 5.7..7.5)
  for (const k of KEYS) {{
    pcbM.box(k.cx - 6.2, k.cx + 5.0, k.cy + 0.5, k.cy + 6.5, 5.7, 7.5, [0.14, 0.14, 0.17, 1]);
  }}
  // 2x Owlab V3 2u Milky-White PCB Stabilizers
  for (const k of KEYS) {{
    if (!k.stab) continue;
    const dx = 11.938;
    for (const s of [-1, 1]) {{
      pcbM.box(k.cx + s*dx - 3.3, k.cx + s*dx + 3.3, k.cy - 8.5, k.cy + 6.8, 9.1, 17.5, [0.93, 0.91, 0.86, 1]);
      pcbM.box(k.cx + s*dx - 1.5, k.cx + s*dx + 1.5, k.cy - 1.5, k.cy + 1.5, 17.5, 20.8, [0.96, 0.94, 0.90, 1]);
    }}
    pcbM.box(k.cx - dx, k.cx + dx, k.cy - 8.2, k.cy - 6.9, 10.0, 11.3, [0.92, 0.78, 0.32, 1]);
  }}
  const meshPCB = pcbM.build();

  // Part C: 5x M2x5/6 Black Screws
  const scrM = new MB();
  for (const [mx, my] of MOUNTS) {{
    scrM.cylZ(mx, my, 4.2, 9.1, 1.0, [0.35, 0.38, 0.44, 1], 10);
    scrM.cylZ(mx, my, 9.1, 10.4, 2.3, [0.16, 0.18, 0.22, 1], 12);
  }}
  const meshScrews = scrM.build();

  // Part D: 6x MX Mechanical Switches
  const swM = new MB();
  for (const k of KEYS) {{
    swM.box(k.cx-6.8, k.cx+6.8, k.cy-6.8, k.cy+6.8, 9.1, 14.1, [0.18, 0.20, 0.24, 1]);
    swM.box(k.cx-6.4, k.cx+6.4, k.cy-6.4, k.cy+6.4, 14.1, 19.8, [0.84, 0.88, 0.94, 1]);
    const stemC = k.name === "LShift" ? [0.95, 0.42, 0.48, 1] : [0.32, 0.76, 0.98, 1];
    swM.box(k.cx-2.1, k.cx+2.1, k.cy-0.65, k.cy+0.65, 19.8, 23.4, stemC);
    swM.box(k.cx-0.65, k.cx+0.65, k.cy-2.1, k.cy+2.1, 19.8, 23.4, stemC);
  }}
  const meshSwitches = swM.build();

  // Part E: 6x Sculpted Keycaps
  const capM = new MB();
  for (const k of KEYS) capM.keycap(k.cx, k.cy, k.w, k.prof, k.col, k.homing);
  const meshCaps = capM.build();

  // Grid
  const gArr = [];
  for (let i=-120;i<=120;i+=15) {{ gArr.push(i,-1.6,-90, i,-1.6,90, -120,-1.6,i, 120,-1.6,i); }}
  const gridBuf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, gridBuf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(gArr), gl.STATIC_DRAW);

  // ===================== STEP-BY-STEP ASSEMBLY LOGIC (PER-EDITION DYNAMIC!) =====================
  // vis/lift indices: 0=pad, 1=bottom, 2=weights, 3=pcb, 4=screws, 5=plate, 6=switches, 7=top+palmLid, 8=caps
  const BASE_STEPS = [
    {{ vis: [1, 1, 1, 0, 0, 0, 0, 0, 0], lift: [0, 0, 14, 0, 0, 0, 0, 0, 0] }},
    {{ vis: [1, 1, 1, 1, 0, 0, 0, 0, 0], lift: [0, 0, 0, 14, 0, 0, 0, 0, 0] }},
    {{ vis: [1, 1, 1, 1, 1, 0, 0, 0, 0], lift: [0, 0, 0, 0, 16, 0, 0, 0, 0] }},
    {{ vis: [1, 1, 1, 1, 1, 1, 0, 0, 0], lift: [0, 0, 0, 0, 0, 16, 0, 0, 0] }},
    {{ vis: [1, 1, 1, 1, 1, 1, 1, 0, 0], lift: [0, 0, 0, 0, 0, 0, 18, 0, 0] }},
    {{ vis: [1, 1, 1, 1, 1, 1, 1, 1, 0], lift: [0, 0, 0, 0, 0, 0, 0, 22, 0] }},
    {{ vis: [1, 1, 1, 1, 1, 1, 1, 1, 1], lift: [0, 0, 0, 0, 0, 0, 0, 0, 0] }},
  ];
  function getSteps(ed) {{
    const s1 = ed === "palm"
      ? {{
          title: "底壳装 6 粒防滑圆脚贴 + 前仓码硬币",
          desc: "<strong>第 1 步（底壳 + 防滑沉槽 + 配重仓）</strong>：0 支撑打出 <code>case_bottom_palmrest.stl</code>，底面 6 颗 <code>Ø15.6×1.0mm</code> 沉槽贴入 <strong>Ø15×2mm 圆形硅胶脚垫</strong>；前方 12.9mm 均匀大平仓可码 <strong>84~98 枚一角硬币（269~314g）</strong>！",
        }}
      : ed === "minislope"
      ? {{
          title: "底壳装 6 粒防滑圆脚贴 + 可选迷你配重",
          desc: "<strong>第 1 步（16.5° 斜托底壳 + 前脚垫直撑）</strong>：正放 0 支撑打出 <code>case_bottom_mini_slope.stl</code>，底面 6 颗沉槽贴入 <strong>Ø15×2mm 硅胶圆脚垫</strong>（前排位于 Y=-83 直撑坡底零前倾）；前斜仓内可选塞入 <strong>4mm 汽车配重块或 6 摞×3 枚一角硬币（~58~100g）</strong>！",
        }}
      : {{
          title: "紧凑底壳装 6 粒防滑圆脚贴",
          desc: "<strong>第 1 步（紧凑底壳 + 防滑沉槽）</strong>：0 支撑打出 <code>case_bottom_0deg_fdm_flat.stl</code>，底面 6 颗 <code>Ø15.6×1.0mm</code> 沉槽贴入现货 <strong>Ø15×2mm 圆形硅胶脚垫</strong>（免剪刀零露胶），主板仓自带 6 组凯华轴座防顶脱支撑砧。",
        }};
    const s6 = ed === "palm"
      ? {{
          title: "咔嗒合上一体无缝 CNC 齐平上盖",
          desc: "<strong>第 6 步（一体无缝卡扣合体）</strong>：把倒扣平打 0 支撑的 <code>top_cover_palmrest.stl</code> 垂直按下！键盘区到 0° 掌托完全无缝一体，6 组四周隐藏卡扣「咔嗒」锁入底壳，中段隔筋严密封闭硬币仓。",
        }}
      : ed === "minislope"
      ? {{
          title: "合上双 PEI 主上盖 + 16.5° 翻扣掌缘盖",
          desc: "<strong>第 6 步（双大面纹理 PEI 独立合体）</strong>：先垂直按下直通侧墙主上盖 <code>top_cover_mini_slope.stl</code>，再将 16.5° 纹理 PEI 掌缘面板 <code>palm_slope_lid.stl</code> 沿 16.5° 法向咔嗒扣入前斜仓！两盖间呈对称双凸弧影线槽，日后任意顺序拆卸均 0 刮擦，前端暗槽免金属工具 1 秒无损抠开！",
        }}
      : {{
          title: "咔嗒合上紧凑 CNC 齐平上盖",
          desc: "<strong>第 6 步（齐平卡扣合体）</strong>：把倒扣平贴纹理 PEI 打印的 <code>top_cover_pla.stl</code> 垂直按下，4 组低应变悬臂卡扣咔嗒锁紧，侧面合体成连续 1.0mm CNC V 型腰线。",
        }};
    const s7 = ed === "palm"
      ? "<strong>第 7 步（完工开打）</strong>：扣上 <code>2.25u LShift</code>、<code>A S D F</code>、<code>2.75u 凸面短空格</code>，左手掌根自然搭在 0° 齐平磨砂掌托上，刷入 Vial 1000Hz 固件即可开打《In Falsus》！"
      : ed === "minislope"
      ? "<strong>第 7 步（完工开打）</strong>：扣上 6 颗键帽，手掌下 1/4 缘自然贴合在 <strong>16.5° 纹理 PEI 缓坡掌缘盖</strong>上，腕部经前端 5.8mm 低圆唇自然过渡至桌面，防滑不硌手！"
      : "<strong>第 7 步（完工开打）</strong>：扣上 6 颗键帽，紧凑无掌托小巧便携，前缘 5 阶圆润凸弧防硌手，插线即可开打《In Falsus》！";
    const meta = [
      s1,
      {{
        title: "焊好 PCB + 装上 2 组 2u PCB 卫星轴",
        desc: "<strong>第 2 步（主板入壳）</strong>：在 v2 PCB 上焊好 RP2040-Zero（顶边贯通 U 型开窗 0 垫高）、6 个加宽焊盘凯华 1511 轴座和 12×12×6mm Esc，装上 2 组 1.6mm PCB 卫星轴（卡扣/螺丝通用），顺着 14mm USB-C 槽口放进主板仓。",
      }},
      {{
        title: "拧紧 5 颗 M2×6 螺丝固定主板",
        desc: "<strong>第 3 步（锁紧主板）</strong>：把 5 颗 <code>M2×6</code> 带垫自攻螺丝拧入底壳 5 根 Ø6.2mm 圆形加强筋螺柱（Ø1.65mm 黄金自攻底孔，手拧贴紧不晃即停）。",
      }},
      {{
        title: "盖上 6 支柱防翘 1.6mm 定位板",
        desc: "<strong>第 4 步（放定位板）</strong>：把 0 支撑倒打的 <code>plate_1.6mm_pla.stl</code>（带 6 根 3.35mm 调平防翘支柱）轻放于 PCB 上方，6 颗轴全在支撑凸包内、零跷跷板。",
      }},
      {{
        title: "咔嗒插入 6 颗 MX 机械轴",
        desc: "<strong>第 5 步（装轴合体）</strong>：把 6 颗 MX 轴穿过定位板 <code>14.15×14.15mm</code> 方孔按进凯华热插拔座，轴体把定位板和 PCB 牢牢夹紧锁定！",
      }},
      s6,
      {{ title: "装上 6 颗键帽 → 成品完工！", desc: s7 }},
    ];
    return BASE_STEPS.map((b, i) => ({{ ...b, ...meta[i] }}));
  }}
  let STEPS = getSteps("palm");

  const THEMES = [
    {{ bot: [0.16,0.18,0.22], plate: [0.22,0.25,0.30], top: [0.45,0.49,0.56] }}, // 黑底+太空灰顶
    {{ bot: [0.14,0.16,0.20], plate: [0.20,0.22,0.26], top: [0.21,0.23,0.28] }}, // 全哑光黑
    {{ bot: [0.16,0.18,0.22], plate: [0.22,0.25,0.30], top: [0.86,0.85,0.81] }}, // 黑底+象牙白顶
    {{ bot: [0.15,0.28,0.48], plate: [0.22,0.28,0.38], top: [0.82,0.86,0.90] }}, // 深蓝底+灰白顶
  ];

  const initDist = Math.round(282 * camScale());
  const initPanX = defPanX(-26);
  const st = {{
    edition: "palm", // "palm" or "compact"
    step: 6,
    explode: 0,
    theme: 0,
    labels: !isMobile(),
    xrayTop: false,
    playing: false,
    yaw: -0.48, pitch: 0.62, dist: initDist, panX: initPanX, panY: 8,
    tyaw: -0.48, tpitch: 0.62, tdist: initDist, tpanX: initPanX, tpanY: 8,
    curLift: [0,0,0,0,0,0,0,0,0],
  }};

  const stepList = document.getElementById("stepList");
  const stepDesc = document.getElementById("stepDesc");
  const stepBadge = document.getElementById("stepBadge");
  const exRange = document.getElementById("exRange");
  const exVal = document.getElementById("exVal");

  function rebuildStepButtons() {{
    stepList.innerHTML = "";
    STEPS.forEach((s, i) => {{
      const b = document.createElement("button");
      b.className = "step-btn";
      b.innerHTML = `<span class="num">${{i+1}}</span><span>${{s.title}}</span>`;
      b.onclick = () => {{ stopPlay(); setStep(i); }};
      stepList.appendChild(b);
    }});
  }}
  rebuildStepButtons();

  function setStep(idx) {{
    st.step = idx;
    stepBadge.textContent = `${{idx+1}} / ${{STEPS.length}}`;
    stepDesc.innerHTML = STEPS[idx].desc;
    [...stepList.children].forEach((b, i) => {{
      b.className = "step-btn" + (i === idx ? " active" : (i < idx ? " done" : ""));
    }});
  }}
  setStep(6);

  let playTimer = null;
  const btnPlay = document.getElementById("btnPlay");
  function stopPlay() {{
    st.playing = false;
    btnPlay.textContent = "▶ 自动播放组装";
    if (playTimer) {{ clearInterval(playTimer); playTimer = null; }}
  }}
  btnPlay.onclick = () => {{
    if (st.playing) {{ stopPlay(); return; }}
    st.playing = true;
    st.explode = 0; exRange.value = 0; exVal.textContent = "0%";
    btnPlay.textContent = "⏸ 暂停播放";
    let cur = 0;
    setStep(0);
    playTimer = setInterval(() => {{
      cur++;
      if (cur >= STEPS.length) {{ stopPlay(); return; }}
      setStep(cur);
    }}, 2200);
  }};

  document.getElementById("btnExplodeToggle").onclick = () => {{
    stopPlay();
    setStep(6);
    const target = st.explode > 0.3 ? 0 : 0.85;
    st.explode = target;
    exRange.value = Math.round(target * 100);
    exVal.textContent = exRange.value + "%";
    st.tdist = Math.round((target > 0 ? (st.edition === "palm" ? 395 : 355) : (st.edition === "palm" ? 282 : 248)) * camScale());
    st.tpanX = defPanX(-26);
    st.tpanY = target > 0 ? 50 : 8;
  }};
  exRange.oninput = () => {{
    stopPlay(); setStep(6);
    st.explode = exRange.value / 100;
    exVal.textContent = exRange.value + "%";
  }};

  const edBadge = document.getElementById("edBadge");
  const edSub = document.getElementById("edSub");
  const bottomBar = document.getElementById("bottomBar");
  const mobileFooter = document.getElementById("mobileFooter");
  function setEdition(ed) {{
    st.edition = ed;
    STEPS = getSteps(ed);
    rebuildStepButtons();
    setStep(st.step);
    document.querySelectorAll("#edBtns .btn").forEach(x => x.classList.toggle("active", x.dataset.ed === ed));
    if (ed === "palm") {{
      edBadge.textContent = "3件套0支撑";
      edSub.textContent = "外寸 148.5 × 135.0 × 17.5 mm · 0° 一体无缝磨砂上盖 + 12.9mm 均匀大平配重仓 + 6 组内藏卡扣";
      const sum = "<strong>3 件套掌托一体版总量：</strong>掌托底壳 92g + 6支柱定位板 14g + 一体无缝上盖 57g ≈ <strong>163g PETG（全 0 支撑 · X1C 2 盘）</strong>";
      bottomBar.innerHTML = sum + " · 左键旋转 / 滚轮缩放";
      mobileFooter.innerHTML = sum;
      st.tdist = Math.round((st.explode > 0.2 ? 395 : 282) * camScale());
    }} else if (ed === "minislope") {{
      edBadge.textContent = "4件一盘0支撑";
      edSub.textContent = "外寸 148.5 × 114.6 × 17.5 mm · 双大面平贴纹理 PEI（主上盖 + 16.5° 翻扣掌缘盖）+ 直通侧墙连贯腰线 + 迷你配重仓";
      const sum = "<strong>4 件套 16.5° 小掌托版总量：</strong>底壳 81g + 定位板 14g + 主上盖 28g + PEI掌缘盖 20g ≈ <strong>143g PETG（全 0 支撑 · 256×256 一盘直出）</strong>";
      bottomBar.innerHTML = sum + " · 左键旋转 / 滚轮缩放";
      mobileFooter.innerHTML = sum;
      st.tdist = Math.round((st.explode > 0.2 ? 380 : 272) * camScale());
    }} else {{
      edBadge.textContent = "3件套0支撑";
      edSub.textContent = "外寸 148.5 × 77.5 × 17.5 mm（含键帽 ~26.2mm）· CNC 齐平腰线 + 圆润前缘大倒角 + 内藏纯卡扣";
      const sum = "<strong>3 件套紧凑版总量：</strong>底壳 58g + 6支柱定位板 14g + 齐平卡扣上盖 28g ≈ <strong>100g PETG（全 0 支撑 · X1C 1 盘）</strong>";
      bottomBar.innerHTML = sum + " · 左键旋转 / 滚轮缩放";
      mobileFooter.innerHTML = sum;
      st.tdist = Math.round((st.explode > 0.2 ? 355 : 248) * camScale());
    }}
    st.tpanX = defPanX(-26);
  }}
  document.querySelectorAll("#edBtns .btn").forEach(b => {{
    b.onclick = () => setEdition(b.dataset.ed);
  }});

  document.querySelectorAll("#themeBtns .btn").forEach(b => {{
    b.onclick = () => {{
      st.theme = Number(b.dataset.theme);
      document.querySelectorAll("#themeBtns .btn").forEach(x => x.classList.toggle("active", x === b));
    }};
  }});

  const vBtns = ["vIso","vTop","vUsb"].map(id => document.getElementById(id));
  function setV(id, yaw, pitch, dist, px=-26, py=8) {{
    vBtns.forEach(b => b.classList.toggle("active", b.id === id));
    st.tyaw=yaw; st.tpitch=pitch; st.tdist=Math.round(dist * camScale()); st.tpanX=defPanX(px); st.tpanY=py;
  }}
  document.getElementById("vIso").onclick = () => setV("vIso", -0.48, 0.62, st.edition==="palm"?282:248, -26, 8);
  document.getElementById("vTop").onclick = () => setV("vTop", 0.0, 1.52, st.edition==="palm"?290:232, -22, 10);
  document.getElementById("vUsb").onclick = () => setV("vUsb", Math.PI - 0.36, 0.36, 225, 16, 10);

  const bLabels = document.getElementById("bLabels"), bXray = document.getElementById("bXray");
  bLabels.classList.toggle("active", st.labels);
  bLabels.onclick = () => {{ st.labels = !st.labels; bLabels.classList.toggle("active", st.labels); }};
  bXray.onclick   = () => {{ st.xrayTop = !st.xrayTop; bXray.classList.toggle("active", st.xrayTop); }};

  let lastMob = isMobile();
  window.addEventListener("resize", () => {{
    const nowMob = isMobile();
    if (nowMob !== lastMob) {{
      lastMob = nowMob;
      st.tpanX = defPanX(-26);
      st.tdist = Math.round((st.edition === "palm" ? 282 : 248) * camScale());
    }}
  }});

  window.setAssemblyState = (o) => {{
    stopPlay();
    if (typeof o.edition === "string") setEdition(o.edition);
    if (typeof o.step === "number") setStep(o.step);
    if (typeof o.explode === "number") {{ st.explode = o.explode; exRange.value = Math.round(o.explode*100); exVal.textContent = exRange.value+"%"; }}
    if (typeof o.theme === "number") st.theme = o.theme;
    if (typeof o.yaw === "number") st.yaw = st.tyaw = o.yaw;
    if (typeof o.pitch === "number") st.pitch = st.tpitch = o.pitch;
    if (typeof o.dist === "number") st.dist = st.tdist = o.dist;
    if (typeof o.panX === "number") st.panX = st.tpanX = o.panX;
    if (typeof o.panY === "number") st.panY = st.tpanY = o.panY;
    if (typeof o.xrayTop === "boolean") {{ st.xrayTop = o.xrayTop; bXray.classList.toggle("active", st.xrayTop); }}
    const ex = st.explode;
    const exOff = [-18*ex, 0, 26*ex, 22*ex, 36*ex, 50*ex, 70*ex, 100*ex, 126*ex];
    for (let i=0;i<9;i++) st.curLift[i] = ex > 0.01 ? exOff[i] : STEPS[st.step].lift[i];
    render();
  }};

  let drag=0, lx=0, ly=0;
  glCanvas.addEventListener("contextmenu", e => e.preventDefault());
  glCanvas.addEventListener("mousedown", e => {{ drag = e.button===2?2:1; lx=e.clientX; ly=e.clientY; }});
  window.addEventListener("mouseup", () => drag=0);
  window.addEventListener("mousemove", e => {{
    if (!drag) return;
    const dx=e.clientX-lx, dy=e.clientY-ly; lx=e.clientX; ly=e.clientY;
    if (drag===1) {{ st.tyaw -= dx*0.008; st.tpitch = Math.max(-1.2, Math.min(1.54, st.tpitch + dy*0.008)); }}
    else {{ st.tpanX -= dx*0.2; st.tpanY += dy*0.2; }}
  }});
  glCanvas.addEventListener("wheel", e => {{ e.preventDefault(); st.tdist = Math.max(95, Math.min(520, st.tdist + e.deltaY*0.18)); }}, {{ passive: false }});

  // Mobile Touch Controls: 1-finger orbit, 2-finger pinch zoom & pan
  let tMode = 0, tLx = 0, tLy = 0, tPinchD = 0;
  function touchDist(t0, t1) {{ return Math.hypot(t1.clientX - t0.clientX, t1.clientY - t0.clientY); }}
  glCanvas.addEventListener("touchstart", e => {{
    if (e.touches.length === 1) {{
      tMode = 1; tLx = e.touches[0].clientX; tLy = e.touches[0].clientY;
    }} else if (e.touches.length >= 2) {{
      tMode = 2;
      tPinchD = touchDist(e.touches[0], e.touches[1]);
      tLx = 0.5 * (e.touches[0].clientX + e.touches[1].clientX);
      tLy = 0.5 * (e.touches[0].clientY + e.touches[1].clientY);
    }}
  }}, {{ passive: true }});
  glCanvas.addEventListener("touchmove", e => {{
    if (!tMode) return;
    e.preventDefault();
    if (tMode === 1 && e.touches.length === 1) {{
      const dx = e.touches[0].clientX - tLx, dy = e.touches[0].clientY - tLy;
      tLx = e.touches[0].clientX; tLy = e.touches[0].clientY;
      st.tyaw -= dx * 0.010;
      st.tpitch = Math.max(-1.2, Math.min(1.54, st.tpitch + dy * 0.010));
    }} else if (e.touches.length >= 2) {{
      const d = touchDist(e.touches[0], e.touches[1]);
      const mx = 0.5 * (e.touches[0].clientX + e.touches[1].clientX);
      const my = 0.5 * (e.touches[0].clientY + e.touches[1].clientY);
      if (tMode === 2 && tPinchD > 10) {{
        st.tdist = Math.max(95, Math.min(520, st.tdist * (tPinchD / Math.max(10, d))));
        st.tpanX -= (mx - tLx) * 0.25;
        st.tpanY += (my - tLy) * 0.25;
      }}
      tMode = 2; tPinchD = d; tLx = mx; tLy = my;
    }}
  }}, {{ passive: false }});
  glCanvas.addEventListener("touchend", e => {{
    if (e.touches.length === 0) tMode = 0;
    else if (e.touches.length === 1) {{
      tMode = 1; tLx = e.touches[0].clientX; tLy = e.touches[0].clientY;
    }}
  }}, {{ passive: true }});

  function drawMesh(m, vp, eye, offY, tint, alpha=1.0) {{
    gl.useProgram(prog);
    gl.uniformMatrix4fv(gl.getUniformLocation(prog, "uMVP"), false, vp);
    gl.uniform3fv(gl.getUniformLocation(prog, "uOff"), [0, offY, 0]);
    gl.uniform3fv(gl.getUniformLocation(prog, "uEye"), eye);
    gl.uniform1f(gl.getUniformLocation(prog, "uAlpha"), alpha);
    if (tint) {{
      gl.uniform3fv(gl.getUniformLocation(prog, "uTint"), tint);
      gl.uniform1f(gl.getUniformLocation(prog, "uUseTint"), 1.0);
    }} else {{
      gl.uniform3fv(gl.getUniformLocation(prog, "uTint"), [0,0,0]);
      gl.uniform1f(gl.getUniformLocation(prog, "uUseTint"), 0.0);
    }}
    const lp = gl.getAttribLocation(prog, "aPos"), ln = gl.getAttribLocation(prog, "aNorm"), lc = gl.getAttribLocation(prog, "aCol");
    gl.bindBuffer(gl.ARRAY_BUFFER, m.posBuf); gl.enableVertexAttribArray(lp); gl.vertexAttribPointer(lp, 3, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ARRAY_BUFFER, m.normBuf); gl.enableVertexAttribArray(ln); gl.vertexAttribPointer(ln, 3, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ARRAY_BUFFER, m.colBuf); gl.enableVertexAttribArray(lc); gl.vertexAttribPointer(lc, 4, gl.FLOAT, false, 0, 0);
    gl.drawArrays(gl.TRIANGLES, 0, m.count);
  }}

  function rrect(ctx, x, y, w, h, r) {{
    ctx.beginPath(); ctx.moveTo(x+r,y); ctx.arcTo(x+w,y,x+w,y+h,r); ctx.arcTo(x+w,y+h,x,y+h,r);
    ctx.arcTo(x,y+h,x,y,r); ctx.arcTo(x,y,x+w,y,r); ctx.closePath();
  }}

  function render() {{
    const dpr = Math.min(window.devicePixelRatio||1, 2);
    const rect = stageEl.getBoundingClientRect();
    const w = Math.max(1, Math.round(rect.width)), h = Math.max(1, Math.round(rect.height));
    if (glCanvas.width !== Math.round(w*dpr) || glCanvas.height !== Math.round(h*dpr)) {{
      glCanvas.width = Math.round(w*dpr); glCanvas.height = Math.round(h*dpr);
      ovCanvas.width = Math.round(w*dpr); ovCanvas.height = Math.round(h*dpr);
      ctx2d.setTransform(dpr, 0, 0, dpr, 0, 0);
      gl.viewport(0, 0, glCanvas.width, glCanvas.height);
    }}
    st.yaw += (st.tyaw - st.yaw)*0.14; st.pitch += (st.tpitch - st.pitch)*0.14;
    st.dist += (st.tdist - st.dist)*0.14; st.panX += (st.tpanX - st.panX)*0.14; st.panY += (st.tpanY - st.panY)*0.14;

    const ex = st.explode;
    const exOff = [-18*ex, 0, 26*ex, 22*ex, 36*ex, 50*ex, 70*ex, 100*ex, 126*ex];
    const vis = ex > 0.01 ? [1,1,1,1,1,1,1,1,1] : STEPS[st.step].vis;
    for (let i=0;i<9;i++) {{
      const tgtL = ex > 0.01 ? exOff[i] : STEPS[st.step].lift[i];
      st.curLift[i] += (tgtL - st.curLift[i]) * 0.16;
    }}

    gl.clearColor(0,0,0,0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);

    const tgt = [st.panX, st.panY, 0];
    const eye = [
      tgt[0] + st.dist * Math.cos(st.pitch) * Math.sin(st.yaw),
      tgt[1] + st.dist * Math.sin(st.pitch),
      tgt[2] + st.dist * Math.cos(st.pitch) * Math.cos(st.yaw)
    ];
    const vp = mul4(persp(34*Math.PI/180, w/h, 1, 1400), lookAt(eye, tgt, [0,1,0]));

    // Grid
    gl.useProgram(lprog);
    gl.uniformMatrix4fv(gl.getUniformLocation(lprog, "uMVP"), false, vp);
    gl.uniform3fv(gl.getUniformLocation(lprog, "uOff"), [0, 0, 0]);
    gl.uniform4fv(gl.getUniformLocation(lprog, "uCol"), [1,1,1,0.05]);
    gl.bindBuffer(gl.ARRAY_BUFFER, gridBuf);
    const lp = gl.getAttribLocation(lprog, "aPos");
    gl.enableVertexAttribArray(lp); gl.vertexAttribPointer(lp, 3, gl.FLOAT, false, 0, 0);
    gl.drawArrays(gl.LINES, 0, gArr.length / 3);

    const th = THEMES[st.theme];
    const isPalm = st.edition === "palm";
    const isMini = st.edition === "minislope";
    if (vis[0]) drawMesh(isPalm ? meshPadPalm : isMini ? meshPadMiniSlope : meshPadCompact, vp, eye, st.curLift[0], null, 1.0);
    if (vis[1]) drawMesh(isPalm ? stlBottomPalm : isMini ? stlBottomMiniSlope : stlBottomCompact, vp, eye, st.curLift[1], th.bot, 1.0);
    if (vis[2] && isPalm) drawMesh(meshWeights, vp, eye, st.curLift[2], null, 1.0);
    if (vis[2] && isMini) drawMesh(meshWeightsMini, vp, eye, st.curLift[2], null, 1.0);
    if (vis[3]) drawMesh(meshPCB,      vp, eye, st.curLift[3], null, 1.0);
    if (vis[4]) drawMesh(meshScrews,   vp, eye, st.curLift[4], null, 1.0);
    if (vis[5]) drawMesh(stlPlate,     vp, eye, st.curLift[5], th.plate, 1.0);
    if (vis[6]) drawMesh(meshSwitches, vp, eye, st.curLift[6], null, 1.0);
    if (vis[8]) drawMesh(meshCaps,     vp, eye, st.curLift[8], null, 1.0);
    if (vis[7]) {{
      const topMesh = isPalm ? stlTopPalm : isMini ? stlTopMiniSlope : stlTopCompact;
      if (st.xrayTop) {{
        gl.depthMask(false);
        drawMesh(topMesh, vp, eye, st.curLift[7], th.top, 0.34);
        if (isMini) drawMesh(stlPalmSlopeLid, vp, eye, st.curLift[7] * 0.82, th.top, 0.34);
        gl.depthMask(true);
      }} else {{
        drawMesh(topMesh, vp, eye, st.curLift[7], th.top, 1.0);
        if (isMini) drawMesh(stlPalmSlopeLid, vp, eye, st.curLift[7] * 0.82, th.top, 1.0);
      }}
    }}

    // 2D Annotations
    ctx2d.clearRect(0, 0, w, h);
    if (!st.labels) return;
    const annos = [];
    if (ex > 0.25) {{
      annos.push({{ t: "⑦ 6 颗键帽 (LShift 2.25u / ASDF / Space 2.75u)", a: cadToGL(107, -38, 25 + st.curLift[8]), p: cadToGL(148, -26, 36 + st.curLift[8]), col: "#60a5fa" }});
      annos.push({{ t: isPalm ? "⑥ 一体无缝掌托上盖 (top_cover_palmrest.stl · 0支撑)" : isMini ? "⑥ 双 PEI 顶盖 (top_cover_mini_slope + palm_slope_lid)" : "⑥ CNC 齐平键盘上盖 (top_cover_pla.stl · 0支撑)", a: cadToGL(16, 4, 17 + st.curLift[7]), p: cadToGL(-10, 24, 28 + st.curLift[7]), col: "#e2e8f0" }});
      if (isPalm) {{
        annos.push({{ t: "★ 140×53×12.9mm 均匀大平配重仓 (可码 84~98 枚一角硬币)", a: cadToGL(68, -86, 5 + st.curLift[2]), p: cadToGL(-8, -96, 14 + st.curLift[2]), col: "#fbbf24" }});
      }} else if (isMini) {{
        annos.push({{ t: "★ 16.5° PEI 翻扣掌缘盖 + 可选迷你配重仓 (palm_slope_lid.stl)", a: cadToGL(68, -76, 12 + st.curLift[7] * 0.82), p: cadToGL(-10, -88, 20 + st.curLift[7] * 0.82), col: "#34d399" }});
      }}
      annos.push({{ t: "⑤ 6 颗 MX 机械轴 + ④ 6支柱 1.6mm 定位板", a: cadToGL(100, 0, 16 + st.curLift[5]), p: cadToGL(154, 10, 18 + st.curLift[5]), col: "#38bdf8" }});
      annos.push({{ t: "③ 5× M2×6 螺丝 + 焊好卫星轴的 PCB", a: cadToGL(130, -19, 9 + st.curLift[3]), p: cadToGL(156, -18, 10 + st.curLift[3]), col: "#34d399" }});
      annos.push({{ t: isPalm ? "② 一体掌托底壳 (case_bottom_palmrest.stl)" : isMini ? "② 16.5° 斜托底壳 (case_bottom_mini_slope.stl)" : "② 紧凑底壳 (case_bottom_0deg_fdm_flat.stl)", a: cadToGL(68, isPalm?-114:isMini?-92:-56, 6), p: cadToGL(140, isPalm?-122:isMini?-104:-66, 2), col: "#fbbf24" }});
    }} else if (st.step === 6) {{
      annos.push({{ t: "圆形倒角 Esc 指窝 + 内套筒遮绿板", a: cadToGL(4.5, 6.0, 15.1), p: cadToGL(10, 22, 26), col: "#ff7b54" }});
      annos.push({{ t: "BOOT / RESET 双针孔 (左BOOT右RESET)", a: cadToGL(18.0, -1.8, 17.5), p: cadToGL(48, 24, 34), col: "#58a6ff" }});
      annos.push({{ t: isMini ? "直通侧墙 + Z=11.5→13.9° 连续 CNC 腰线" : "连续 CNC 齐平腰线 + 隐藏内卡扣", a: cadToGL(141, -18, 11.5), p: cadToGL(124, 24, 28), col: "#7ee787" }});
      if (isPalm) {{
        annos.push({{ t: "0° 一体无缝磨砂掌托 (12.9mm 均匀大平仓)", a: cadToGL(68, -88, 17.5), p: cadToGL(68, -124, 24), col: "#fbbf24" }});
      }} else if (isMini) {{
        annos.push({{ t: "16.5° 平贴纹理 PEI 翻扣掌缘盖 (双凸弧影线槽 · 0刮擦)", a: cadToGL(68, -76, 11.5), p: cadToGL(68, -108, 22), col: "#fbbf24" }});
      }} else {{
        annos.push({{ t: "前缘圆润防硌手大倒角 (R4.5 外圆角)", a: cadToGL(68, -56.5, 14.8), p: cadToGL(66, -68, 22), col: "#fbbf24" }});
      }}
    }}
    const mob = isMobile();
    ctx2d.font = (mob ? "600 10px " : "600 11.5px ") + "-apple-system, BlinkMacSystemFont, PingFang SC, sans-serif";
    ctx2d.textAlign = "center"; ctx2d.textBaseline = "middle";
    const safeLeft = mob ? 8 : Math.min(368, w * 0.34);
    const padX = mob ? 10 : 16;
    const minY = mob ? 16 : 22;
    const maxY = mob ? h - 16 : h - 56;
    for (const an of annos) {{
      const pa = projPt(an.a, vp, w, h), pp = projPt(an.p, vp, w, h);
      if (!pa || !pp) continue;
      const tw = ctx2d.measureText(an.t).width;
      const lx = Math.max(safeLeft + tw/2 + 8, Math.min(w - tw/2 - padX, pp[0]));
      const ly = Math.max(minY, Math.min(maxY, pp[1]));
      ctx2d.strokeStyle = an.col; ctx2d.lineWidth = 1.5;
      ctx2d.beginPath(); ctx2d.moveTo(pa[0], pa[1]); ctx2d.lineTo(lx, ly); ctx2d.stroke();
      ctx2d.fillStyle = an.col; ctx2d.beginPath(); ctx2d.arc(pa[0], pa[1], mob ? 2.6 : 3.2, 0, Math.PI*2); ctx2d.fill();
      ctx2d.fillStyle = "rgba(12, 16, 24, 0.92)";
      ctx2d.strokeStyle = an.col; ctx2d.lineWidth = 1;
      const rh = mob ? 18 : 20;
      rrect(ctx2d, lx-tw/2-6, ly-rh/2, tw+12, rh, 6); ctx2d.fill(); ctx2d.stroke();
      ctx2d.fillStyle = "#eef2f7"; ctx2d.fillText(an.t, lx, ly);
    }}
  }}
  (function loop() {{ render(); requestAnimationFrame(loop); }})();
}})();
</script>
</body>
</html>
"""

out_path = os.path.join(PREVIEW_DIR, "assembly_3d.html")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(HTML)
print("Generated:", out_path, os.path.getsize(out_path), "bytes")
