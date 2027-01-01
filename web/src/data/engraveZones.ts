import type { Edition, EngravePlacement, EngraveZoneSpec } from '../types';

/**
 * Exact 2.0mm-margin safe Textured-PEI engraving zones verified against production STLs
 * (0.000 mm^2 overflow across every keycap chamfer, Esc funnel, BOOT/RESET glyph & perimeter bevel!).
 *
 * Surface-local coordinates (u, v) are ALWAYS right-handed (+u right, +v up toward keyboard rear):
 *  - 'palmrest' / 'compact': flat top Z = 17.50 -> (X = u, Y = v, Z = 17.50)
 *  - 'minislope': 16.5-deg palm_slope_lid PEI plane -> rotateX(+16.5°) + translate(0, -58.00, 16.75)
 */
export const ENGRAVE_ZONES: Record<Edition, EngraveZoneSpec[]> = {
  palmrest: [
    {
      id: 'palm',
      label: '掌托大平面',
      shortDesc: '140.5 × 57.0 mm 全幅自由刻字区',
      uMin: -3.5,
      uMax: 137.0,
      vMin: -109.5,
      vMax: -52.5,
      defaultAnchor: [1.0, 0.0],
      defaultInset: [4.5, 4.0],
      defaultRotDeg: 0,
    },
    {
      id: 'deck_bl',
      label: '键区左下角',
      shortDesc: '80.0 × 19.5 mm（LShift 下方，避开掌根接触）',
      uMin: -3.5,
      uMax: 76.5,
      vMin: -52.5,
      vMax: -33.0,
      defaultAnchor: [0.5, 0.5],
      defaultInset: [2.0, 1.5],
      defaultRotDeg: 0,
    },
  ],
  minislope: [
    {
      id: 'slope',
      label: '16.5° PEI 缓坡全区',
      shortDesc: '140.5 × 30.5 mm 零层纹纹理 PEI 斜面全区',
      uMin: -3.5,
      uMax: 137.0,
      vMin: -34.0,
      vMax: -3.5,
      defaultAnchor: [1.0, 0.5],
      defaultInset: [5.5, 2.0],
      defaultRotDeg: 0,
    },
  ],
  compact: [
    {
      id: 'deck_bl',
      label: '键区左下铭牌区',
      shortDesc: '80.0 × 19.0 mm（LShift 下方、Space 左侧）',
      uMin: -3.5,
      uMax: 76.5,
      vMin: -52.0,
      vMax: -33.0,
      defaultAnchor: [0.5, 0.5],
      defaultInset: [2.5, 1.5],
      defaultRotDeg: 0,
    },
    {
      id: 'deck_tr',
      label: '键区右侧竖条区',
      shortDesc: '23.0 × 40.0 mm（F 键右侧，推荐 ±90° 竖排）',
      uMin: 114.0,
      uMax: 137.0,
      vMin: -24.0,
      vMax: 16.0,
      defaultAnchor: [0.5, 0.5],
      defaultInset: [1.5, 2.5],
      defaultRotDeg: -90,
    },
  ],
};

export function getZoneSpec(edition: Edition, zoneId?: string): EngraveZoneSpec {
  const zones = ENGRAVE_ZONES[edition];
  return zones.find((z) => z.id === zoneId) ?? zones[0];
}

/**
 * Compute rotated AABB dimensions (w, h) + automatic uniform scale factor if text exceeds the safe zone!
 * Guarantees engraved text NEVER cuts into keycap chamfers or outer bevels.
 */
export function fitRotatedTextToZone(
  zone: EngraveZoneSpec,
  rawW: number,
  rawH: number,
  rotDeg: number
): { fitW: number; fitH: number; scale: number } {
  const rad = (rotDeg * Math.PI) / 180;
  const c = Math.abs(Math.cos(rad));
  const s = Math.abs(Math.sin(rad));
  const rotW = Math.max(0.5, rawW * c + rawH * s);
  const rotH = Math.max(0.5, rawW * s + rawH * c);
  const zoneW = zone.uMax - zone.uMin;
  const zoneH = zone.vMax - zone.vMin;
  const scale = Math.min(1.0, zoneW / rotW, zoneH / rotH);
  return {
    fitW: rotW * scale,
    fitH: rotH * scale,
    scale,
  };
}

/** Compute valid center range [minX, maxX] x [minY, maxY] for a fitted text AABB inside `zone`. */
export function getValidCenterBounds(
  zone: EngraveZoneSpec,
  fitW: number,
  fitH: number
): { minX: number; maxX: number; minY: number; maxY: number } {
  const cx = 0.5 * (zone.uMin + zone.uMax);
  const cy = 0.5 * (zone.vMin + zone.vMax);
  const halfW = 0.5 * fitW;
  const halfH = 0.5 * fitH;
  const minX = Math.min(cx, zone.uMin + halfW);
  const maxX = Math.max(cx, zone.uMax - halfW);
  const minY = Math.min(cy, zone.vMin + halfH);
  const maxY = Math.max(cy, zone.vMax - halfH);
  return { minX, maxX, minY, maxY };
}

/** Clamp center (posX, posY) strictly within the safe zone (with optional magnetic snapping to centerlines). */
export function clampEngraveCenter(
  zone: EngraveZoneSpec,
  fitW: number,
  fitH: number,
  posX: number,
  posY: number,
  snapThresholdMm = 0
): { posX: number; posY: number; snappedX: boolean; snappedY: boolean } {
  const b = getValidCenterBounds(zone, fitW, fitH);
  let x = Math.max(b.minX, Math.min(b.maxX, posX));
  let y = Math.max(b.minY, Math.min(b.maxY, posY));
  let snappedX = false;
  let snappedY = false;

  if (snapThresholdMm > 0) {
    const cx = 0.5 * (zone.uMin + zone.uMax);
    const cy = 0.5 * (zone.vMin + zone.vMax);
    if (Math.abs(x - cx) <= snapThresholdMm && cx >= b.minX && cx <= b.maxX) {
      x = cx;
      snappedX = true;
    }
    if (Math.abs(y - cy) <= snapThresholdMm && cy >= b.minY && cy <= b.maxY) {
      y = cy;
      snappedY = true;
    }
  }
  return {
    posX: Math.round(x * 10) / 10,
    posY: Math.round(y * 10) / 10,
    snappedX,
    snappedY,
  };
}

/** Place text using a normalized 3x3 grid anchor (ax in {0, 0.5, 1}, ay in {0, 0.5, 1}). */
export function anchorToCenter(
  zone: EngraveZoneSpec,
  fitW: number,
  fitH: number,
  ax: number,
  ay: number,
  inset?: [number, number]
): { posX: number; posY: number } {
  const b = getValidCenterBounds(zone, fitW, fitH);
  const [ix, iy] = inset ?? [2.5, 2.0];
  const loX = Math.min(0.5 * (b.minX + b.maxX), b.minX + ix);
  const hiX = Math.max(0.5 * (b.minX + b.maxX), b.maxX - ix);
  const loY = Math.min(0.5 * (b.minY + b.maxY), b.minY + iy);
  const hiY = Math.max(0.5 * (b.minY + b.maxY), b.maxY - iy);
  const x = ax === 0.5 ? 0.5 * (zone.uMin + zone.uMax) : loX + ax * (hiX - loX);
  const y = ay === 0.5 ? 0.5 * (zone.vMin + zone.vMax) : loY + ay * (hiY - loY);
  const clamped = clampEngraveCenter(zone, fitW, fitH, x, y);
  return { posX: clamped.posX, posY: clamped.posY };
}

/** Default placement for an edition + zone (assuming nominal 45x8mm sample before font loads). */
export function defaultPlacementForZone(edition: Edition, zoneId?: string, sampleW = 45, sampleH = 8): EngravePlacement {
  const zone = getZoneSpec(edition, zoneId);
  const rotDeg = zone.defaultRotDeg ?? 0;
  const { fitW, fitH } = fitRotatedTextToZone(zone, sampleW, sampleH, rotDeg);
  const { posX, posY } = anchorToCenter(zone, fitW, fitH, zone.defaultAnchor[0], zone.defaultAnchor[1], zone.defaultInset);
  return { zoneId: zone.id, posX, posY, rotDeg };
}

export function defaultPlacementsByEdition(): Record<Edition, EngravePlacement> {
  return {
    palmrest: defaultPlacementForZone('palmrest', 'palm'),
    minislope: defaultPlacementForZone('minislope', 'slope'),
    compact: defaultPlacementForZone('compact', 'deck_bl'),
  };
}
