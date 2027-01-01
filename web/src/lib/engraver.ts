/**
 * Browser-side REAL 3D Boolean Engraving & Watertight Binary STL Exporter
 * Powered by `manifold-3d` (WebAssembly) + `opentype.js`!
 *
 * - Runs 100% locally in the browser (zero backend, works on GitHub Pages!)
 * - Loads the exact pre-flipped `top_cover_palmrest.stl`, un-flips to assembly coords,
 *   converts any Latin/Chinese/custom TTF text into exact 2D polygons, performs real 3D
 *   boolean subtraction on the palm-rest bottom-right flat zone, and outputs:
 *     1) Live Three.js BufferGeometry of the carved top cover (assembly coords)
 *     2) Live Three.js BufferGeometry of the 0.40mm recessed letter solid (for AMS 2-color preview!)
 *     3) Exact pre-flipped watertight binary `.stl` Blob ready for 0-support slicing!
 */

import * as THREE from 'three';
import * as opentype from 'opentype.js';
import type { ManifoldToplevel, Manifold, CrossSection } from 'manifold-3d';
import type { EngraveEdition } from '../types';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
let manifoldModPromise: Promise<ManifoldToplevel> | null = null;
const baseStlBuffers: Partial<Record<EngraveEdition, Promise<ArrayBuffer>>> = {};
let latinFontPromise: Promise<opentype.Font> | null = null;
let cjkFontPromise: Promise<opentype.Font> | null = null;

const Y_MID_PALM = -47.50;
const Z_TOP = 17.50;

// Exact 16.5-deg Textured-PEI Snap-On Palm Lid constants (matching cad/generate_cad.py 100%!)
const MINI_THETA_DEG = 16.5;
const MINI_Y_CREST = -58.00;
const MINI_Z_CREST = 16.75;
const MINI_V_CENTER = 19.50;

// On-demand open-source Bold Simplified Chinese font (CDN with fallback)
const CJK_FONT_URLS = [
  'https://cdn.jsdelivr.net/gh/googlefonts/noto-cjk@main/Sans/SubsetOTF/SC/NotoSansSC-Bold.otf',
  'https://fastly.jsdelivr.net/gh/googlefonts/noto-cjk@main/Sans/SubsetOTF/SC/NotoSansSC-Bold.otf',
];

async function getManifold(): Promise<ManifoldToplevel> {
  if (!manifoldModPromise) {
    manifoldModPromise = (async () => {
      const mod = await import('manifold-3d');
      const wasm = await mod.default({
        locateFile: () => './wasm/manifold.wasm',
      });
      wasm.setup();
      return wasm;
    })();
  }
  return manifoldModPromise;
}

async function getBaseTopStl(edition: EngraveEdition): Promise<ArrayBuffer> {
  if (!baseStlBuffers[edition]) {
    const url = edition === 'minislope' ? './stl/palm_slope_lid.stl' : './stl/top_cover_palmrest.stl';
    baseStlBuffers[edition] = fetch(url).then((r) => {
      if (!r.ok) throw new Error(`Failed to fetch base STL (${url}): ${r.status}`);
      return r.arrayBuffer();
    });
  }
  return baseStlBuffers[edition]!;
}

async function getLatinFont(): Promise<opentype.Font> {
  if (!latinFontPromise) {
    latinFontPromise = fetch('./fonts/latin-bold.ttf')
      .then((r) => r.arrayBuffer())
      .then((buf) => opentype.parse(buf));
  }
  return latinFontPromise;
}

export async function getCjkFont(onProgress?: (msg: string) => void): Promise<opentype.Font> {
  if (!cjkFontPromise) {
    cjkFontPromise = (async () => {
      let lastErr: unknown = null;
      for (const url of CJK_FONT_URLS) {
        try {
          onProgress?.('正在按需下载思源黑体中文 Bold 字库（首次约 8MB）...');
          const res = await fetch(url);
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          const buf = await res.arrayBuffer();
          return opentype.parse(buf);
        } catch (err) {
          lastErr = err;
        }
      }
      cjkFontPromise = null;
      throw new Error(`中文字库拉取失败（可点击下方导入本机任意 .ttf/.otf 粗体字体）：${String(lastErr)}`);
    })();
  }
  return cjkFontPromise;
}

export function parseCustomFont(buf: ArrayBuffer): opentype.Font {
  return opentype.parse(buf);
}

/** Parse binary STL into welded Manifold mesh (deduplicating vertices to 1e-4 mm for watertight topology). */
function binaryStlToManifold(wasm: ManifoldToplevel, buffer: ArrayBuffer): Manifold {
  const view = new DataView(buffer);
  const triCount = view.getUint32(80, true);
  const vertMap = new Map<string, number>();
  const vertList: number[] = [];
  const triVerts = new Uint32Array(triCount * 3);

  let offset = 84;
  for (let i = 0; i < triCount; i++) {
    offset += 12; // skip normal
    for (let k = 0; k < 3; k++) {
      const x = view.getFloat32(offset, true);
      const y = view.getFloat32(offset + 4, true);
      const z = view.getFloat32(offset + 8, true);
      offset += 12;
      const key = `${Math.round(x * 10000)},${Math.round(y * 10000)},${Math.round(z * 10000)}`;
      let idx = vertMap.get(key);
      if (idx === undefined) {
        idx = vertList.length / 3;
        vertMap.set(key, idx);
        vertList.push(x, y, z);
      }
      triVerts[i * 3 + k] = idx;
    }
    offset += 2; // attribute byte count
  }

  const mesh = new wasm.Mesh({
    numProp: 3,
    vertProperties: new Float32Array(vertList),
    triVerts,
  });
  return new wasm.Manifold(mesh);
}

/** Convert Manifold mesh to Three.js BufferGeometry (with flat-shaded / sharp vertex normals). */
function manifoldToThreeGeometry(m: Manifold): THREE.BufferGeometry {
  const mesh = m.getMesh();
  const geom = new THREE.BufferGeometry();
  const triCount = mesh.triVerts.length / 3;
  const positions = new Float32Array(triCount * 9);
  for (let i = 0; i < triCount * 3; i++) {
    const vi = mesh.triVerts[i] * mesh.numProp;
    positions[i * 3] = mesh.vertProperties[vi];
    positions[i * 3 + 1] = mesh.vertProperties[vi + 1];
    positions[i * 3 + 2] = mesh.vertProperties[vi + 2];
  }
  geom.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geom.computeVertexNormals();
  return geom;
}

/** Serialize Manifold directly to a watertight binary STL Blob. */
function manifoldToBinaryStlBlob(m: Manifold, headerLabel: string): Blob {
  const mesh = m.getMesh();
  const triCount = mesh.triVerts.length / 3;
  const buf = new ArrayBuffer(84 + triCount * 50);
  const view = new DataView(buf);
  const enc = new TextEncoder().encode(headerLabel.slice(0, 79));
  new Uint8Array(buf, 0, enc.length).set(enc);
  view.setUint32(80, triCount, true);

  let off = 84;
  for (let t = 0; t < triCount; t++) {
    const i0 = mesh.triVerts[t * 3] * mesh.numProp;
    const i1 = mesh.triVerts[t * 3 + 1] * mesh.numProp;
    const i2 = mesh.triVerts[t * 3 + 2] * mesh.numProp;
    const x0 = mesh.vertProperties[i0], y0 = mesh.vertProperties[i0 + 1], z0 = mesh.vertProperties[i0 + 2];
    const x1 = mesh.vertProperties[i1], y1 = mesh.vertProperties[i1 + 1], z1 = mesh.vertProperties[i1 + 2];
    const x2 = mesh.vertProperties[i2], y2 = mesh.vertProperties[i2 + 1], z2 = mesh.vertProperties[i2 + 2];

    const ux = x1 - x0, uy = y1 - y0, uz = z1 - z0;
    const vx = x2 - x0, vy = y2 - y0, vz = z2 - z0;
    let nx = uy * vz - uz * vy;
    let ny = uz * vx - ux * vz;
    let nz = ux * vy - uy * vx;
    const len = Math.hypot(nx, ny, nz) || 1;
    nx /= len; ny /= len; nz /= len;

    view.setFloat32(off, nx, true);
    view.setFloat32(off + 4, ny, true);
    view.setFloat32(off + 8, nz, true);
    view.setFloat32(off + 12, x0, true);
    view.setFloat32(off + 16, y0, true);
    view.setFloat32(off + 20, z0, true);
    view.setFloat32(off + 24, x1, true);
    view.setFloat32(off + 28, y1, true);
    view.setFloat32(off + 32, z1, true);
    view.setFloat32(off + 36, x2, true);
    view.setFloat32(off + 40, y2, true);
    view.setFloat32(off + 44, z2, true);
    view.setUint16(off + 48, 0, true);
    off += 50;
  }
  return new Blob([buf], { type: 'application/octet-stream' });
}

/** Convert an opentype.js text path into a clean 2D Manifold CrossSection (EvenOdd rule handles both TTF & OTF!). */
function textToCrossSection(
  wasm: ManifoldToplevel,
  font: opentype.Font,
  text: string,
  capHeightMm: number,
  curveSteps = 8
): CrossSection | null {
  // opentype.getPath uses y-down canvas coords; flip Y (-y) so +Y is up in CAD!
  const fontSize = capHeightMm / 0.72;
  const path = font.getPath(text, 0, 0, fontSize);
  const contours: [number, number][][] = [];
  let cur: [number, number][] = [];
  let cx = 0, cy = 0;

  const pushPt = (x: number, y: number) => {
    const ny = -y;
    if (cur.length > 0) {
      const prev = cur[cur.length - 1];
      if (Math.hypot(x - prev[0], ny - prev[1]) < 1e-4) return;
    }
    cur.push([x, ny]);
  };

  for (const cmd of path.commands) {
    if (cmd.type === 'M') {
      if (cur.length >= 3) contours.push(cur);
      cur = [];
      cx = cmd.x; cy = cmd.y;
      pushPt(cx, cy);
    } else if (cmd.type === 'L') {
      cx = cmd.x; cy = cmd.y;
      pushPt(cx, cy);
    } else if (cmd.type === 'Q') {
      const x0 = cx, y0 = cy;
      for (let i = 1; i <= curveSteps; i++) {
        const t = i / curveSteps, u = 1 - t;
        pushPt(u * u * x0 + 2 * u * t * cmd.x1 + t * t * cmd.x, u * u * y0 + 2 * u * t * cmd.y1 + t * t * cmd.y);
      }
      cx = cmd.x; cy = cmd.y;
    } else if (cmd.type === 'C') {
      const x0 = cx, y0 = cy;
      for (let i = 1; i <= curveSteps; i++) {
        const t = i / curveSteps, u = 1 - t;
        pushPt(
          u ** 3 * x0 + 3 * u * u * t * cmd.x1 + 3 * u * t * t * cmd.x2 + t ** 3 * cmd.x,
          u ** 3 * y0 + 3 * u * u * t * cmd.y1 + 3 * u * t * t * cmd.y2 + t ** 3 * cmd.y
        );
      }
      cx = cmd.x; cy = cmd.y;
    } else if (cmd.type === 'Z') {
      if (cur.length >= 3) contours.push(cur);
      cur = [];
    }
  }
  if (cur.length >= 3) contours.push(cur);
  if (contours.length === 0) return null;

  return new wasm.CrossSection(contours, 'EvenOdd');
}

export interface EngraveBuildResult {
  edition: EngraveEdition;
  topGeometry: THREE.BufferGeometry;
  infillGeometry: THREE.BufferGeometry;
  stlBlob: Blob;
  triCount: number;
  widthMm: number;
  heightMm: number;
}

/**
 * Perform real 3D boolean engraving in WebAssembly on EITHER:
 *  - 'palmrest':  flat bottom-right zone of `top_cover_palmrest.stl` (X_max=132.50, Y_min=-105.50)
 *  - 'minislope': flat Textured-PEI face of `palm_slope_lid.stl` (X_max=131.50, centered at v=19.50, 0-deg overhang!)
 */
export async function buildEngravedTopCover(
  edition: EngraveEdition,
  text: string,
  opts: {
    sizeMm?: number;
    depthMm?: number;
    customFont?: opentype.Font | null;
    onProgress?: (msg: string) => void;
  } = {}
): Promise<EngraveBuildResult> {
  const cleanText = text.trim();
  if (!cleanText) throw new Error('雕刻文字不能为空');

  const isSlope = edition === 'minislope';
  const hasCjk = Array.from(cleanText).some((c) => c.charCodeAt(0) > 0x2e80);
  const depthMm = opts.depthMm ?? 0.40;
  const sizeMm = opts.sizeMm ?? (isSlope ? (hasCjk ? 8.5 : 7.0) : (hasCjk ? 9.0 : 6.5));

  opts.onProgress?.('正在初始化 Manifold WASM 3D 布尔引擎...');
  const [wasm, stlBuf] = await Promise.all([getManifold(), getBaseTopStl(edition)]);

  let font: opentype.Font;
  if (opts.customFont) {
    font = opts.customFont;
  } else if (hasCjk) {
    font = await getCjkFont(opts.onProgress);
  } else {
    font = await getLatinFont();
  }

  opts.onProgress?.('正在转换矢量轮廓并执行 3D 水密布尔雕刻...');
  let cs = textToCrossSection(wasm, font, cleanText, sizeMm, 7);
  if (!cs || cs.isEmpty()) {
    throw new Error('当前字体中未找到这些字符的字形，请尝试更换字体或切换中文/自定义字体。');
  }

  let b = cs.bounds();
  let w = b.max[0] - b.min[0];
  let h = b.max[1] - b.min[1];
  const maxW = isSlope ? 118.0 : 122.0;
  if (w > maxW) {
    const s = maxW / w;
    const scaled = cs.scale([s, s]);
    cs.delete();
    cs = scaled;
    b = cs.bounds();
    w = b.max[0] - b.min[0];
    h = b.max[1] - b.min[1];
  }

  const basePrint = binaryStlToManifold(wasm, stlBuf);
  let carvedAsm: Manifold;
  let carvedPrint: Manifold;
  let infillAsm: Manifold;

  if (isSlope) {
    // `palm_slope_lid.stl` is ALREADY in Textured-PEI flat print coords (w=0 on PEI bed)!
    // Cut directly in print space (0-deg overhang), matching Python `build_minislope_engrave_solid()` 100%,
    // then transform by M_MINI_LID_TO_WORLD = rotateX(180 + 16.5 deg) + translate(0, MINI_Y_CREST, MINI_Z_CREST)!
    const tx = 131.50 - b.max[0];
    const ty = -MINI_V_CENTER - 0.5 * (b.min[1] + b.max[1]);
    const placedCs = cs.translate([tx, ty]);
    cs.delete();
    const cutterPrint = wasm.Manifold.extrude(placedCs, depthMm + 0.25)
      .translate([0, 0, -depthMm])
      .rotate([180, 0, 0]);
    const infillPrint = wasm.Manifold.extrude(placedCs, depthMm)
      .translate([0, 0, -depthMm + 0.01])
      .rotate([180, 0, 0]);
    placedCs.delete();

    carvedPrint = basePrint.subtract(cutterPrint);
    basePrint.delete();
    cutterPrint.delete();

    carvedAsm = carvedPrint.rotate([180 + MINI_THETA_DEG, 0, 0]).translate([0, MINI_Y_CREST, MINI_Z_CREST]);
    infillAsm = infillPrint.rotate([180 + MINI_THETA_DEG, 0, 0]).translate([0, MINI_Y_CREST, MINI_Z_CREST]);
    infillPrint.delete();
  } else {
    // Exact same anchor as Python `build_palm_engrave_solid()`: right edge X=132.50, bottom edge Y=-105.50
    const tx = 132.50 - b.max[0];
    const ty = -105.50 - b.min[1];
    const placedCs = cs.translate([tx, ty]);
    cs.delete();
    const cutter = wasm.Manifold.extrude(placedCs, depthMm + 0.25).translate([0, 0, Z_TOP - depthMm]);
    infillAsm = wasm.Manifold.extrude(placedCs, depthMm).translate([0, 0, Z_TOP - depthMm + 0.01]);
    placedCs.delete();

    const unflip = basePrint.translate([0, -Y_MID_PALM, 0]).rotate([180, 0, 0]).translate([0, Y_MID_PALM, Z_TOP]);
    basePrint.delete();
    carvedAsm = unflip.subtract(cutter);
    unflip.delete();
    cutter.delete();

    carvedPrint = carvedAsm.translate([0, -Y_MID_PALM, -Z_TOP]).rotate([180, 0, 0]).translate([0, Y_MID_PALM, 0]);
  }

  const topGeometry = manifoldToThreeGeometry(carvedAsm);
  const infillGeometry = manifoldToThreeGeometry(infillAsm);
  const label = isSlope
    ? `In Falsus 6K+Esc v2 Engraved 16.5-deg PEI Palm Lid (${cleanText})`
    : `In Falsus 6K+Esc v2 Engraved Palm Top (${cleanText})`;
  const stlBlob = manifoldToBinaryStlBlob(carvedPrint, label);
  const triCount = carvedPrint.numTri();

  carvedAsm.delete();
  carvedPrint.delete();
  infillAsm.delete();

  return {
    edition,
    topGeometry,
    infillGeometry,
    stlBlob,
    triCount,
    widthMm: w,
    heightMm: h,
  };
}
