import React, { type ComponentRef, useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { Canvas, useFrame, useThree, type ThreeEvent } from '@react-three/fiber';
import { ContactShadows, Environment, Lightformer, Line, OrbitControls, useGLTF, useTexture } from '@react-three/drei';
import type {
  AppMode,
  AssemblyRailId,
  ColorConfig,
  Edition,
  EngravePlacement,
  KeycapMaterial,
  PartId,
  SolderRailId,
} from '../types';
import {
  ASSEMBLY_RAILS,
  COIN_STACKS,
  ESC_POS,
  FEET_COMPACT,
  FEET_MINISLOPE,
  FEET_PALM,
  KEYS,
  MINI_COIN_STACKS,
  MOUNT_HOLES,
  PART_CATALOG,
  RP_POS,
  SOLDER_RAILS,
  Z_PCB_BOT,
  Z_PCB_TOP,
} from '../data/parts';
import {
  clampEngraveCenter,
  fitRotatedTextToZone,
  getZoneSpec,
} from '../data/engraveZones';
import {
  MINI_THETA_DEG,
  MINI_Y_CREST,
  MINI_Z_CREST,
  type EngraveBuildResult,
  type EngravePreviewData,
} from '../lib/engraver';

const SCALE = 0.01; // 100mm = 1.0 Three.js unit

function finishRoughness(finish: ColorConfig['finish']): number {
  if (finish === 'cf') return 0.72;
  if (finish === 'satin') return 0.30;
  return 0.54;
}

function finishMetalness(finish: ColorConfig['finish']): number {
  if (finish === 'cf') return 0.14;
  if (finish === 'satin') return 0.08;
  return 0.04;
}

/** Clone a loaded GLTF scene and apply dynamic PBR colors/opacity cleanly without mutating cache. */
function useRecoloredScene(
  url: string,
  materialOverrides: Record<
    string,
    {
      color?: string;
      roughness?: number;
      metalness?: number;
      transparent?: boolean;
      opacity?: number;
      depthWrite?: boolean;
    }
  >
) {
  const { scene } = useGLTF(url);
  const cloned = useMemo(() => {
    const c = scene.clone(true);
    c.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        const m = obj as THREE.Mesh;
        m.castShadow = true;
        m.receiveShadow = true;
        if (m.material) {
          m.material = Array.isArray(m.material)
            ? m.material.map((mm) => mm.clone())
            : m.material.clone();
        }
      }
    });
    return c;
  }, [scene]);

  useEffect(() => {
    cloned.traverse((obj) => {
      if (!(obj as THREE.Mesh).isMesh) return;
      const m = obj as THREE.Mesh;
      const mats = Array.isArray(m.material) ? m.material : [m.material];
      for (const mat of mats) {
        const std = mat as THREE.MeshStandardMaterial;
        const ov = materialOverrides[std.name] || materialOverrides[m.name] || materialOverrides['*'];
        if (!ov) continue;
        if (ov.color) std.color.set(ov.color);
        if (ov.roughness !== undefined) std.roughness = ov.roughness;
        if (ov.metalness !== undefined) std.metalness = ov.metalness;
        if (ov.transparent !== undefined) std.transparent = ov.transparent;
        if (ov.opacity !== undefined) std.opacity = ov.opacity;
        if (ov.depthWrite !== undefined) std.depthWrite = ov.depthWrite;
        std.needsUpdate = true;
      }
    });
  }, [cloned, materialOverrides]);

  return cloned;
}

/** Real PCB model with dynamic soldermask color + real 2K top/bottom silkscreen planes */
function PcbMesh({ pcbMask }: { pcbMask: string }) {
  const pcbScene = useRecoloredScene('./models/pcb_v2.glb', {
    pcb_substrate: { color: pcbMask, roughness: 0.34, metalness: 0.10 },
    pcb_pads: { color: '#e2bd5a', roughness: 0.22, metalness: 0.90 },
  });
  const [topSilk, botSilk] = useTexture(['./textures/pcb_top_silk.png', './textures/pcb_bot_silk.png']);

  useEffect(() => {
    topSilk.colorSpace = THREE.SRGBColorSpace;
    botSilk.colorSpace = THREE.SRGBColorSpace;
    topSilk.anisotropy = 8;
    botSilk.anisotropy = 8;
  }, [topSilk, botSilk]);

  // White PCB looks best with dark ink silkscreen!
  const isLightPcb = pcbMask.toLowerCase() === '#e7e5e4';
  const silkTint = isLightPcb ? '#18181b' : '#f8fafc';

  return (
    <group>
      <primitive object={pcbScene} />
      {/* Top Silkscreen overlay (139.50 x 66.00 mm centered at X=66.75, Y=-18.00, Z=1.62) */}
      <mesh position={[66.75, -18.0, 1.625]}>
        <planeGeometry args={[139.5, 66.0]} />
        <meshStandardMaterial
          map={topSilk}
          color={silkTint}
          transparent
          alphaTest={0.05}
          roughness={0.5}
          metalness={0.0}
          polygonOffset
          polygonOffsetFactor={-1}
        />
      </mesh>
      {/* Bottom Silkscreen overlay (rotated 180 deg around Y to face -Z cleanly) */}
      <mesh position={[66.75, -18.0, -0.025]} rotation={[0, Math.PI, 0]}>
        <planeGeometry args={[139.5, 66.0]} />
        <meshStandardMaterial
          map={botSilk}
          color={silkTint}
          transparent
          alphaTest={0.05}
          roughness={0.5}
          metalness={0.0}
          polygonOffset
          polygonOffsetFactor={-1}
        />
      </mesh>
    </group>
  );
}

/** Real Waveshare RP2040-Zero official STEP-converted GLB */
function Rp2040Mesh() {
  const { scene } = useGLTF('./models/rp2040_zero.glb');
  const cloned = useMemo(() => scene.clone(true), [scene]);
  return <primitive object={cloned} />;
}

/** Real Kailh 1511 socket */
function KailhMesh({ position }: { position: [number, number, number] }) {
  const { scene } = useGLTF('./models/kailh_1511.glb');
  const cloned = useMemo(() => scene.clone(true), [scene]);
  return <primitive object={cloned} position={position} />;
}

/** Real 2u PCB Stabilizer */
function StabMesh({ position }: { position: [number, number, number] }) {
  const { scene } = useGLTF('./models/stab_2u.glb');
  const cloned = useMemo(() => scene.clone(true), [scene]);
  return <primitive object={cloned} position={position} />;
}

/** Real 12x12x6mm Esc Switch */
function EscMesh({ position }: { position: [number, number, number] }) {
  const { scene } = useGLTF('./models/esc_switch.glb');
  const cloned = useMemo(() => scene.clone(true), [scene]);
  return <primitive object={cloned} position={position} />;
}

/** Real 5-pin MX Switch with customizable stem color */
function MxSwitchMesh({ position, stemColor }: { position: [number, number, number]; stemColor: string }) {
  const sc = useRecoloredScene('./models/mx_switch.glb', {
    mx_stem: { color: stemColor, roughness: 0.32, metalness: 0.04 },
    mx_top: { color: '#e2e8f0', transparent: true, opacity: 0.68, roughness: 0.18, metalness: 0.05 },
  });
  return <primitive object={sc} position={position} />;
}

/** Real Sculpted Keycap (supports opaque PBT, Frosted PC translucent, and Crystal Clear PC!) */
function KeycapMesh({
  url,
  position,
  color,
  materialMode,
}: {
  url: string;
  position: [number, number, number];
  color: string;
  materialMode: KeycapMaterial;
}) {
  const { scene } = useGLTF(url);
  const cloned = useMemo(() => scene.clone(true), [scene]);

  useEffect(() => {
    const isClear = materialMode === 'clear';
    const isFrosted = materialMode === 'frosted';
    const isTrans = isClear || isFrosted;
    const mat = new THREE.MeshPhysicalMaterial({
      color: new THREE.Color(color),
      roughness: isClear ? 0.08 : isFrosted ? 0.34 : 0.44,
      metalness: 0.02,
      clearcoat: isClear ? 1.0 : isFrosted ? 0.35 : 0.0,
      clearcoatRoughness: isClear ? 0.06 : 0.25,
      reflectivity: isClear ? 0.95 : 0.5,
      transparent: isTrans,
      opacity: isClear ? 0.34 : isFrosted ? 0.58 : 1.0,
      depthWrite: !isTrans,
    });
    cloned.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        const m = obj as THREE.Mesh;
        m.castShadow = !isTrans;
        m.receiveShadow = true;
        m.renderOrder = isTrans ? 4 : 0;
        m.material = mat;
      }
    });
    return () => mat.dispose();
  }, [cloned, color, materialMode]);

  return <primitive object={cloned} position={position} />;
}

/** Real M2x6 washer screw */
function ScrewMesh({ position }: { position: [number, number, number] }) {
  const { scene } = useGLTF('./models/screw_m2.glb');
  const cloned = useMemo(() => scene.clone(true), [scene]);
  return <primitive object={cloned} position={position} />;
}

/** Real 1-jiao coin stack (default 7 coins for palmrest, 3 coins for minislope, seated flush on 2.45mm floor!) */
function CoinStack({ cx, cy, count = 7 }: { cx: number; cy: number; count?: number }) {
  const { scene } = useGLTF('./models/coin_1jiao.glb');
  const copies = useMemo(() => Array.from({ length: count }, () => scene.clone(true)), [scene, count]);
  return (
    <group position={[cx, cy, 2.45]}>
      {copies.map((c, i) => (
        <primitive key={i} object={c} position={[0, 0, i * 1.67]} />
      ))}
    </group>
  );
}

/** Real Ø15x2mm silicone foot pad */
function FootPadMesh({ position }: { position: [number, number, number] }) {
  const { scene } = useGLTF('./models/foot_pad.glb');
  const cloned = useMemo(() => scene.clone(true), [scene]);
  return <primitive object={cloned} position={position} />;
}

/**
 * Constrained 3D Rail-Draggable Wrapper!
 * Lets the user directly grab a part in 3D space and slide it smoothly along its real assembly axis,
 * displaying dashed rail guides + snap endpoint markers while hovering or dragging.
 */
function RailDraggable({
  id,
  travel,
  guideAnchor,
  accent,
  value,
  enabled,
  activeId,
  onHover,
  onChange,
  onDragStateChange,
  onSelectInspect,
  children,
}: {
  id: string;
  travel: [number, number, number];
  guideAnchor: [number, number, number];
  accent: string;
  value: number;
  enabled: boolean;
  activeId: string | null;
  onHover: (id: string | null) => void;
  onChange: (val: number) => void;
  onDragStateChange: (dragging: boolean) => void;
  onSelectInspect?: () => void;
  children: React.ReactNode;
}) {
  const { camera, gl } = useThree();
  const groupRef = useRef<THREE.Group>(null);
  const [dragging, setDragging] = useState(false);
  const smoothVal = useRef(value);

  useFrame((_, dt) => {
    const target = value;
    smoothVal.current = dragging
      ? target
      : THREE.MathUtils.lerp(smoothVal.current, target, Math.min(1, dt * 14));
    if (groupRef.current) {
      groupRef.current.position.set(
        travel[0] * smoothVal.current,
        travel[1] * smoothVal.current,
        travel[2] * smoothVal.current
      );
    }
  });

  const handlePointerDown = (e: ThreeEvent<PointerEvent>) => {
    if (!enabled) {
      if (onSelectInspect) {
        e.stopPropagation();
        onSelectInspect();
      }
      return;
    }
    e.stopPropagation();
    const el = gl.domElement;
    setDragging(true);
    onHover(id);
    onDragStateChange(true);
    el.style.cursor = 'grabbing';

    // Convert CAD travel vector to Three.js world space via group's parent world matrix!
    const parent = groupRef.current?.parent;
    if (!parent) return;
    parent.updateMatrixWorld();
    const p0 = new THREE.Vector3(0, 0, 0).applyMatrix4(parent.matrixWorld);
    const p1 = new THREE.Vector3(travel[0], travel[1], travel[2]).applyMatrix4(parent.matrixWorld);
    const axisVec = p1.clone().sub(p0);
    const axisLen = axisVec.length();
    if (axisLen < 1e-5) return;
    const axisDir = axisVec.clone().normalize();

    // Build an invisible camera-facing plane containing axisDir through the initial hit point
    const camDir = new THREE.Vector3();
    camera.getWorldDirection(camDir);
    const planeNormal = new THREE.Vector3().crossVectors(axisDir, camDir).cross(axisDir).normalize();
    if (planeNormal.lengthSq() < 1e-4) planeNormal.copy(camDir);
    const dragPlane = new THREE.Plane().setFromNormalAndCoplanarPoint(planeNormal, e.point);

    const startHit = e.point.clone();
    const startVal = value;
    const raycaster = new THREE.Raycaster();
    const ndc = new THREE.Vector2();
    const curHit = new THREE.Vector3();
    let latestVal = startVal;

    const onMove = (ev: PointerEvent) => {
      const rect = el.getBoundingClientRect();
      ndc.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
      ndc.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(ndc, camera);
      if (raycaster.ray.intersectPlane(dragPlane, curHit)) {
        const delta = curHit.clone().sub(startHit).dot(axisDir);
        latestVal = THREE.MathUtils.clamp(startVal + delta / axisLen, 0, 1);
        onChange(latestVal);
      }
    };

    const onUp = () => {
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', onUp);
      // Magnetic snap near endpoints for tactile satisfaction
      if (latestVal < 0.07) onChange(0);
      else if (latestVal > 0.93) onChange(1);
      setDragging(false);
      onDragStateChange(false);
      el.style.cursor = 'auto';
    };

    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
    window.addEventListener('pointercancel', onUp);
  };

  const showGuide = enabled && (dragging || activeId === id || value > 0.02);
  const g0: [number, number, number] = guideAnchor;
  const g1: [number, number, number] = [
    guideAnchor[0] + travel[0],
    guideAnchor[1] + travel[1],
    guideAnchor[2] + travel[2],
  ];

  return (
    <group>
      {/* Visual 3D Assembly Track Rail */}
      {showGuide && (
        <group>
          <Line
            points={[g0, g1]}
            color={accent}
            lineWidth={dragging ? 2.5 : 1.4}
            dashed
            dashSize={2.4}
            gapSize={1.6}
            transparent
            opacity={dragging ? 0.95 : 0.55}
          />
          <mesh position={g0}>
            <sphereGeometry args={[1.1, 14, 14]} />
            <meshBasicMaterial color={accent} transparent opacity={0.85} />
          </mesh>
          <mesh position={g1}>
            <sphereGeometry args={[0.9, 14, 14]} />
            <meshBasicMaterial color={accent} transparent opacity={0.45} />
          </mesh>
        </group>
      )}
      <group
        ref={groupRef}
        onPointerDown={handlePointerDown}
        onPointerOver={(e) => {
          if (!enabled) return;
          e.stopPropagation();
          onHover(id);
          if (!dragging) gl.domElement.style.cursor = 'grab';
        }}
        onPointerOut={() => {
          if (!enabled) return;
          if (!dragging) {
            onHover(null);
            gl.domElement.style.cursor = 'auto';
          }
        }}
      >
        {children}
      </group>
    </group>
  );
}

/**
 * 60 FPS Interactive 3D Surface Engraving Placement Overlay!
 * Renders the safe Textured-PEI boundary + live vector text preview directly on the target PEI plane
 * (works identically on horizontal Z=17.50 AND 16.5-deg sloped palm_slope_lid!), supporting:
 *  - Direct mouse/touch dragging along the PEI surface plane (locks OrbitControls while dragging)
 *  - Real-time 2.0mm safe-zone clamping (impossible to clip into keycap windows or bevels)
 *  - Subtle magnetic snapping to horizontal/vertical zone centerlines with live cyan alignment guides
 */
function EngravePlacementOverlay({
  edition,
  colors,
  placement,
  preview,
  isBakedFresh,
  onPlacementChange,
  onDragStateChange,
}: {
  edition: Edition;
  colors: ColorConfig;
  placement: EngravePlacement;
  preview: EngravePreviewData | null;
  isBakedFresh: boolean;
  onPlacementChange: (next: EngravePlacement) => void;
  onDragStateChange: (dragging: boolean) => void;
}) {
  const { camera, gl } = useThree();
  const surfaceRef = useRef<THREE.Group>(null);
  const [dragging, setDragging] = useState(false);
  const [hovered, setHovered] = useState(false);
  const [snapState, setSnapState] = useState<{ x: boolean; y: boolean }>({ x: false, y: false });

  if (!preview) return null;

  const zone = getZoneSpec(edition, placement.zoneId);
  const { fitW, fitH, scale } = fitRotatedTextToZone(zone, preview.rawWidthMm, preview.rawHeightMm, placement.rotDeg);
  const clamped = clampEngraveCenter(zone, fitW, fitH, placement.posX, placement.posY);
  const planeW = preview.rawWidthMm * scale;
  const planeH = preview.rawHeightMm * scale;
  const rotRad = (placement.rotDeg * Math.PI) / 180;

  const isSlope = edition === 'minislope';
  const surfacePos: [number, number, number] = isSlope ? [0, MINI_Y_CREST, MINI_Z_CREST] : [0, 0, 17.5];
  const surfaceRot: [number, number, number] = isSlope ? [(MINI_THETA_DEG * Math.PI) / 180, 0, 0] : [0, 0, 0];

  const zCx = 0.5 * (zone.uMin + zone.uMax);
  const zCy = 0.5 * (zone.vMin + zone.vMax);
  const zonePts: [number, number, number][] = [
    [zone.uMin, zone.vMin, 0.04],
    [zone.uMax, zone.vMin, 0.04],
    [zone.uMax, zone.vMax, 0.04],
    [zone.uMin, zone.vMax, 0.04],
    [zone.uMin, zone.vMin, 0.04],
  ];

  // Selection box around text (in unrotated text local coords)
  const pad = 1.1;
  const bw = 0.5 * planeW + pad;
  const bh = 0.5 * planeH + pad;
  const boxPts: [number, number, number][] = [
    [-bw, -bh, 0.09],
    [bw, -bh, 0.09],
    [bw, bh, 0.09],
    [-bw, bh, 0.09],
    [-bw, -bh, 0.09],
  ];

  const previewTint = colors.engraveUseAms ? colors.engraveInfill : '#38bdf8';

  const handlePointerDown = (e: ThreeEvent<PointerEvent>) => {
    e.stopPropagation();
    const grp = surfaceRef.current;
    if (!grp) return;
    const el = gl.domElement;
    setDragging(true);
    onDragStateChange(true);
    el.style.cursor = 'grabbing';

    grp.updateMatrixWorld();
    const matW = grp.matrixWorld.clone();
    const invMatW = matW.clone().invert();
    const p0 = new THREE.Vector3(0, 0, 0).applyMatrix4(matW);
    const pN = new THREE.Vector3(0, 0, 1).applyMatrix4(matW).sub(p0).normalize();
    const dragPlane = new THREE.Plane().setFromNormalAndCoplanarPoint(pN, p0);

    const startLocal = e.point.clone().applyMatrix4(invMatW);
    const offX = clamped.posX - startLocal.x;
    const offY = clamped.posY - startLocal.y;

    const raycaster = new THREE.Raycaster();
    const ndc = new THREE.Vector2();
    const curWorld = new THREE.Vector3();

    const onMove = (ev: PointerEvent) => {
      const rect = el.getBoundingClientRect();
      ndc.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
      ndc.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(ndc, camera);
      if (raycaster.ray.intersectPlane(dragPlane, curWorld)) {
        const hitLocal = curWorld.clone().applyMatrix4(invMatW);
        const res = clampEngraveCenter(zone, fitW, fitH, hitLocal.x + offX, hitLocal.y + offY, 1.6);
        setSnapState({ x: res.snappedX, y: res.snappedY });
        onPlacementChange({
          ...placement,
          zoneId: zone.id,
          posX: res.posX,
          posY: res.posY,
        });
      }
    };

    const onUp = () => {
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', onUp);
      setDragging(false);
      setSnapState({ x: false, y: false });
      onDragStateChange(false);
      el.style.cursor = 'auto';
    };

    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
    window.addEventListener('pointercancel', onUp);
  };

  return (
    <group ref={surfaceRef} position={surfacePos} rotation={surfaceRot}>
      {/* Subtle dashed Safe-Zone border (brightens while hovering/dragging or before baking) */}
      {(!isBakedFresh || hovered || dragging) && (
        <Line
          points={zonePts}
          color={dragging ? '#38bdf8' : '#7dd3fc'}
          lineWidth={dragging ? 1.8 : 1.1}
          dashed
          dashSize={2.4}
          gapSize={1.6}
          transparent
          opacity={dragging ? 0.85 : isBakedFresh ? 0.35 : 0.55}
        />
      )}

      {/* Magnetic centerline snap guides while dragging */}
      {dragging && snapState.x && (
        <Line
          points={[
            [zCx, zone.vMin, 0.06],
            [zCx, zone.vMax, 0.06],
          ]}
          color="#22d3ee"
          lineWidth={1.6}
          transparent
          opacity={0.9}
        />
      )}
      {dragging && snapState.y && (
        <Line
          points={[
            [zone.uMin, zCy, 0.06],
            [zone.uMax, zCy, 0.06],
          ]}
          color="#22d3ee"
          lineWidth={1.6}
          transparent
          opacity={0.9}
        />
      )}

      {/* Draggable Text Preview + Hit Box */}
      <group position={[clamped.posX, clamped.posY, 0]} rotation={[0, 0, rotRad]}>
        {/* Invisible comfortable grab hit plane (works even after baking so user can re-drag anytime!) */}
        <mesh
          position={[0, 0, 0.08]}
          onPointerDown={handlePointerDown}
          onPointerOver={(e) => {
            e.stopPropagation();
            setHovered(true);
            if (!dragging) gl.domElement.style.cursor = 'grab';
          }}
          onPointerOut={() => {
            setHovered(false);
            if (!dragging) gl.domElement.style.cursor = 'auto';
          }}
        >
          <planeGeometry args={[Math.max(planeW + 4, 14), Math.max(planeH + 4, 10)]} />
          <meshBasicMaterial transparent opacity={dragging ? 0.14 : hovered ? 0.08 : 0.0} color="#38bdf8" depthWrite={false} />
        </mesh>

        {/* Crisp 60 FPS Hi-DPI Vector Text Plane (hidden only when fresh real 3D carved geometry is shown) */}
        {!isBakedFresh && (
          <mesh position={[0, 0, 0.07]} renderOrder={5}>
            <planeGeometry args={[planeW, planeH]} />
            <meshBasicMaterial
              map={preview.texture}
              color={previewTint}
              transparent
              opacity={colors.engraveUseAms ? 0.96 : 0.88}
              alphaTest={0.04}
              depthWrite={false}
            />
          </mesh>
        )}

        {/* Active selection rectangle */}
        {(!isBakedFresh || hovered || dragging) && (
          <Line
            points={boxPts}
            color={dragging ? '#38bdf8' : hovered ? '#7dd3fc' : '#38bdf8'}
            lineWidth={dragging ? 2.0 : 1.2}
            transparent
            opacity={dragging ? 0.95 : hovered ? 0.75 : isBakedFresh ? 0.0 : 0.45}
          />
        )}
      </group>
    </group>
  );
}

/** Full Keyboard Assembly (Studio + Assembly Rail Mode) */
function FullKeyboardAssembly({
  mode,
  edition,
  colors,
  xray,
  rails,
  activeRail,
  onHoverRail,
  onRailChange,
  onDragStateChange,
  engraveResult,
  engravePreview,
  engravePlacement,
  isEngraveFresh,
  onEngravePlacementChange,
}: {
  mode: AppMode;
  edition: Edition;
  colors: ColorConfig;
  xray: boolean;
  rails: Record<AssemblyRailId, number>;
  activeRail: string | null;
  onHoverRail: (id: string | null) => void;
  onRailChange: (id: AssemblyRailId, val: number) => void;
  onDragStateChange: (d: boolean) => void;
  engraveResult: EngraveBuildResult | null;
  engravePreview: EngravePreviewData | null;
  engravePlacement: EngravePlacement;
  isEngraveFresh: boolean;
  onEngravePlacementChange: (next: EngravePlacement) => void;
}) {
  const isPalm = edition === 'palmrest';
  const isMiniSlope = edition === 'minislope';
  const dragEnabled = mode === 'assembly';
  const rough = finishRoughness(colors.finish);
  const met = finishMetalness(colors.finish);

  const botUrl = isPalm
    ? './models/case_bottom_palmrest.glb'
    : isMiniSlope
      ? './models/case_bottom_mini_slope.glb'
      : './models/case_bottom_compact.glb';
  const topUrl = isPalm
    ? './models/top_cover_palmrest.glb'
    : isMiniSlope
      ? './models/top_cover_mini_slope.glb'
      : './models/top_cover_compact.glb';

  const botScene = useRecoloredScene(botUrl, {
    '*': {
      color: colors.bottomCase,
      roughness: rough,
      metalness: met,
      transparent: xray,
      opacity: xray ? 0.28 : 1.0,
      depthWrite: !xray,
    },
  });

  const topScene = useRecoloredScene(topUrl, {
    '*': {
      color: colors.topCover,
      roughness: rough,
      metalness: met,
      transparent: xray,
      opacity: xray ? 0.28 : 1.0,
      depthWrite: !xray,
    },
  });

  const palmLidScene = useRecoloredScene('./models/palm_slope_lid.glb', {
    '*': {
      color: colors.topCover,
      roughness: rough,
      metalness: met,
      transparent: xray,
      opacity: xray ? 0.28 : 1.0,
      depthWrite: !xray,
    },
  });

  const plateScene = useRecoloredScene('./models/plate.glb', {
    '*': {
      color: colors.plate,
      roughness: 0.48,
      metalness: 0.04,
      transparent: xray,
      opacity: xray ? 0.65 : 1.0,
    },
  });

  const railMap = useMemo(() => Object.fromEntries(ASSEMBLY_RAILS.map((r) => [r.id, r])), []);
  const feet = isPalm ? FEET_PALM : isMiniSlope ? FEET_MINISLOPE : FEET_COMPACT;

  const centerY = isPalm ? -47.5 : isMiniSlope ? -37.3 : -18.75;

  return (
    <group rotation={[-Math.PI / 2, 0, 0]} scale={SCALE}>
      <group position={[-66.75, -centerY, 0]}>
        {/* Base Reference: Bottom Case (fixed anchor at Z=0) */}
        <primitive object={botScene} />

        {/* Rail: 6x Ø15x2mm Silicone Feet (slide downward along -Z rail!) */}
        <RailDraggable
          id="feet"
          travel={railMap.feet.travel}
          guideAnchor={railMap.feet.guideAnchor}
          accent={railMap.feet.accent}
          value={rails.feet}
          enabled={dragEnabled}
          activeId={activeRail}
          onHover={onHoverRail}
          onChange={(v) => onRailChange('feet', v)}
          onDragStateChange={onDragStateChange}
        >
          {feet.map(([fx, fy], idx) => (
            <FootPadMesh key={idx} position={[fx, fy, 1.0]} />
          ))}
        </RailDraggable>

        {/* Rail: Optional 1-Jiao Coin Stacks (Palm-Rest 12x7 / Mini-Slope 6x3) */}
        {(isPalm || isMiniSlope) && (
          <RailDraggable
            id="coins"
            travel={railMap.coins.travel}
            guideAnchor={railMap.coins.guideAnchor}
            accent={railMap.coins.accent}
            value={rails.coins}
            enabled={dragEnabled}
            activeId={activeRail}
            onHover={onHoverRail}
            onChange={(v) => onRailChange('coins', v)}
            onDragStateChange={onDragStateChange}
          >
            {(isPalm ? COIN_STACKS : MINI_COIN_STACKS).map(([cx, cy], idx) => (
              <CoinStack key={idx} cx={cx} cy={cy} count={isPalm ? 7 : 3} />
            ))}
          </RailDraggable>
        )}

        {/* Rail: Populated PCB Assembly (PCB + RP2040-Zero + Esc + 6x Kailh + 2x Stabs) */}
        <RailDraggable
          id="pcb_unit"
          travel={railMap.pcb_unit.travel}
          guideAnchor={railMap.pcb_unit.guideAnchor}
          accent={railMap.pcb_unit.accent}
          value={rails.pcb_unit}
          enabled={dragEnabled}
          activeId={activeRail}
          onHover={onHoverRail}
          onChange={(v) => onRailChange('pcb_unit', v)}
          onDragStateChange={onDragStateChange}
        >
          <group position={[0, 0, Z_PCB_BOT]}>
            <PcbMesh pcbMask={colors.pcbMask} />
            <group position={[RP_POS[0], RP_POS[1], 1.6]}>
              <Rp2040Mesh />
            </group>
            <EscMesh position={[ESC_POS[0], ESC_POS[1], 1.6]} />
            {KEYS.map((k) => (
              <KailhMesh key={`k_${k.name}`} position={[k.cx, k.cy, 0.0]} />
            ))}
            {KEYS.filter((k) => k.hasStab).map((k) => (
              <StabMesh key={`st_${k.name}`} position={[k.cx, k.cy, 1.6]} />
            ))}
          </group>
        </RailDraggable>

        {/* Rail: 5x M2x6 Washer Screws */}
        <RailDraggable
          id="screws"
          travel={railMap.screws.travel}
          guideAnchor={railMap.screws.guideAnchor}
          accent={railMap.screws.accent}
          value={rails.screws}
          enabled={dragEnabled}
          activeId={activeRail}
          onHover={onHoverRail}
          onChange={(v) => onRailChange('screws', v)}
          onDragStateChange={onDragStateChange}
        >
          {MOUNT_HOLES.map(([mx, my], idx) => (
            <ScrewMesh key={idx} position={[mx, my, Z_PCB_TOP]} />
          ))}
        </RailDraggable>

        {/* Rail: 6-Pillar 1.6mm Switch Plate */}
        <RailDraggable
          id="plate"
          travel={railMap.plate.travel}
          guideAnchor={railMap.plate.guideAnchor}
          accent={railMap.plate.accent}
          value={rails.plate}
          enabled={dragEnabled}
          activeId={activeRail}
          onHover={onHoverRail}
          onChange={(v) => onRailChange('plate', v)}
          onDragStateChange={onDragStateChange}
        >
          <primitive object={plateScene} />
        </RailDraggable>

        {/* Rail: 6x Real 5-Pin MX Mechanical Switches */}
        <RailDraggable
          id="switches"
          travel={railMap.switches.travel}
          guideAnchor={railMap.switches.guideAnchor}
          accent={railMap.switches.accent}
          value={rails.switches}
          enabled={dragEnabled}
          activeId={activeRail}
          onHover={onHoverRail}
          onChange={(v) => onRailChange('switches', v)}
          onDragStateChange={onDragStateChange}
        >
          {KEYS.map((k) => (
            <MxSwitchMesh key={`sw_${k.name}`} position={[k.cx, k.cy, Z_PCB_TOP]} stemColor={colors.switchStem} />
          ))}
        </RailDraggable>

        {/* Rail: Main Top Cover (switches live to REAL WASM-engraved mesh on Palm-Rest & Compact editions!) */}
        <RailDraggable
          id="top_cover"
          travel={railMap.top_cover.travel}
          guideAnchor={railMap.top_cover.guideAnchor}
          accent={railMap.top_cover.accent}
          value={rails.top_cover}
          enabled={dragEnabled}
          activeId={activeRail}
          onHover={onHoverRail}
          onChange={(v) => onRailChange('top_cover', v)}
          onDragStateChange={onDragStateChange}
        >
          {(isPalm || edition === 'compact') && isEngraveFresh && engraveResult && engraveResult.edition === edition ? (
            <group>
              <mesh geometry={engraveResult.topGeometry} castShadow receiveShadow>
                <meshStandardMaterial
                  color={colors.topCover}
                  roughness={rough}
                  metalness={met}
                  transparent={xray}
                  opacity={xray ? 0.28 : 1.0}
                  depthWrite={!xray}
                />
              </mesh>
              {colors.engraveUseAms && !xray && (
                <mesh geometry={engraveResult.infillGeometry}>
                  <meshStandardMaterial color={colors.engraveInfill} roughness={0.40} metalness={0.05} />
                </mesh>
              )}
            </group>
          ) : (
            <primitive object={topScene} />
          )}
        </RailDraggable>

        {/* Rail: 16.5-deg Textured-PEI Snap-On Palm Lid (Mini-Slope Edition Only, slides cleanly along 16.5-deg normal!) */}
        {isMiniSlope && (
          <RailDraggable
            id="palm_lid"
            travel={railMap.palm_lid.travel}
            guideAnchor={railMap.palm_lid.guideAnchor}
            accent={railMap.palm_lid.accent}
            value={rails.palm_lid}
            enabled={dragEnabled}
            activeId={activeRail}
            onHover={onHoverRail}
            onChange={(v) => onRailChange('palm_lid', v)}
            onDragStateChange={onDragStateChange}
          >
            {isEngraveFresh && engraveResult && engraveResult.edition === 'minislope' ? (
              <group>
                <mesh geometry={engraveResult.topGeometry} castShadow receiveShadow>
                  <meshStandardMaterial
                    color={colors.topCover}
                    roughness={rough}
                    metalness={met}
                    transparent={xray}
                    opacity={xray ? 0.28 : 1.0}
                    depthWrite={!xray}
                  />
                </mesh>
                {colors.engraveUseAms && !xray && (
                  <mesh geometry={engraveResult.infillGeometry}>
                    <meshStandardMaterial color={colors.engraveInfill} roughness={0.40} metalness={0.05} />
                  </mesh>
                )}
              </group>
            ) : (
              <primitive object={palmLidScene} />
            )}
          </RailDraggable>
        )}

        {/* 60 FPS Interactive 3D Surface Engraving Placement & Drag Overlay (Studio mode, all 3 editions!) */}
        {mode === 'studio' && !xray && (
          <EngravePlacementOverlay
            edition={edition}
            colors={colors}
            placement={engravePlacement}
            preview={engravePreview}
            isBakedFresh={isEngraveFresh}
            onPlacementChange={onEngravePlacementChange}
            onDragStateChange={onDragStateChange}
          />
        )}

        {/* Rail: 6x Sculpted PBT Keycaps */}
        <RailDraggable
          id="keycaps"
          travel={railMap.keycaps.travel}
          guideAnchor={railMap.keycaps.guideAnchor}
          accent={railMap.keycaps.accent}
          value={rails.keycaps}
          enabled={dragEnabled}
          activeId={activeRail}
          onHover={onHoverRail}
          onChange={(v) => onRailChange('keycaps', v)}
          onDragStateChange={onDragStateChange}
        >
          {KEYS.map((k) => {
            const capColor =
              k.role === 'space'
                ? colors.keycapSpace
                : k.role === 'mod'
                  ? colors.keycapMod
                  : colors.keycapAlpha;
            return (
              <KeycapMesh
                key={`cap_${k.name}`}
                url={k.model}
                position={[k.cx, k.cy, 19.3]}
                color={capColor}
                materialMode={colors.keycapMaterial}
              />
            );
          })}
        </RailDraggable>
      </group>
    </group>
  );
}

/** Interactive PCB Soldering Teaching Stage (Flip Front/Back + Drag Every Component onto Real Pads/Slot!) */
function SolderingStage({
  colors,
  solderFlipBack,
  solderRails,
  activeRail,
  onHoverRail,
  onRailChange,
  onDragStateChange,
}: {
  colors: ColorConfig;
  solderFlipBack: boolean;
  solderRails: Record<SolderRailId, number>;
  activeRail: string | null;
  onHoverRail: (id: string | null) => void;
  onRailChange: (id: SolderRailId, val: number) => void;
  onDragStateChange: (d: boolean) => void;
}) {
  const flipRef = useRef<THREE.Group>(null);
  const railMap = useMemo(() => Object.fromEntries(SOLDER_RAILS.map((r) => [r.id, r])), []);

  useFrame((_, dt) => {
    if (!flipRef.current) return;
    const targetRotZ = solderFlipBack ? Math.PI : 0;
    flipRef.current.rotation.z = THREE.MathUtils.lerp(flipRef.current.rotation.z, targetRotZ, Math.min(1, dt * 8));
  });

  return (
    <group ref={flipRef} position={[0, 0.16, 0]}>
      <group rotation={[-Math.PI / 2, 0, 0]} scale={SCALE * 1.15}>
        <group position={[-66.75, 18.0, -0.8]}>
          {/* Fixed Centerpiece: Real v2 PCB with 11.6x18.8mm Milled Slot */}
          <PcbMesh pcbMask={colors.pcbMask} />

          {/* Front Rail 1: Waveshare RP2040-Zero dropping into Milled Slot + 18 SMD Pads */}
          <RailDraggable
            id="rp2040"
            travel={railMap.rp2040.travel}
            guideAnchor={railMap.rp2040.guideAnchor}
            accent={railMap.rp2040.accent}
            value={solderRails.rp2040}
            enabled
            activeId={activeRail}
            onHover={onHoverRail}
            onChange={(v) => onRailChange('rp2040', v)}
            onDragStateChange={onDragStateChange}
          >
            <group position={[RP_POS[0], RP_POS[1], 1.6]}>
              <Rp2040Mesh />
            </group>
          </RailDraggable>

          {/* Front Rail 2: 12x12x6mm Esc Tactile Switch dropping into 4 PTH holes */}
          <RailDraggable
            id="esc_switch"
            travel={railMap.esc_switch.travel}
            guideAnchor={railMap.esc_switch.guideAnchor}
            accent={railMap.esc_switch.accent}
            value={solderRails.esc_switch}
            enabled
            activeId={activeRail}
            onHover={onHoverRail}
            onChange={(v) => onRailChange('esc_switch', v)}
            onDragStateChange={onDragStateChange}
          >
            <EscMesh position={[ESC_POS[0], ESC_POS[1], 1.6]} />
          </RailDraggable>

          {/* Back Rail 3: 6x Kailh 1511 Hotswap Sockets sliding onto B.Cu widened pads */}
          <RailDraggable
            id="kailh_sockets"
            travel={railMap.kailh_sockets.travel}
            guideAnchor={railMap.kailh_sockets.guideAnchor}
            accent={railMap.kailh_sockets.accent}
            value={solderRails.kailh_sockets}
            enabled
            activeId={activeRail}
            onHover={onHoverRail}
            onChange={(v) => onRailChange('kailh_sockets', v)}
            onDragStateChange={onDragStateChange}
          >
            {KEYS.map((k) => (
              <KailhMesh key={`sk_${k.name}`} position={[k.cx, k.cy, 0.0]} />
            ))}
          </RailDraggable>

          {/* Rail 4: 2x 2u PCB Stabilizers */}
          <RailDraggable
            id="stabilizers"
            travel={railMap.stabilizers.travel}
            guideAnchor={railMap.stabilizers.guideAnchor}
            accent={railMap.stabilizers.accent}
            value={solderRails.stabilizers}
            enabled
            activeId={activeRail}
            onHover={onHoverRail}
            onChange={(v) => onRailChange('stabilizers', v)}
            onDragStateChange={onDragStateChange}
          >
            {KEYS.filter((k) => k.hasStab).map((k) => (
              <StabMesh key={`sst_${k.name}`} position={[k.cx, k.cy, 1.6]} />
            ))}
          </RailDraggable>
        </group>
      </group>
    </group>
  );
}

/** Isolated Part Inspector Turntable (Centers any real part cleanly at origin!) */
function PartInspectorStage({
  partId,
  edition,
  colors,
  engraveResult,
}: {
  partId: PartId;
  edition: Edition;
  colors: ColorConfig;
  engraveResult: EngraveBuildResult | null;
}) {
  const spec = PART_CATALOG[partId];
  const isPalm = edition === 'palmrest';
  const isMiniSlope = edition === 'minislope';
  const rough = finishRoughness(colors.finish);
  const met = finishMetalness(colors.finish);

  const modelUrl =
    partId === 'top_cover'
      ? isPalm
        ? './models/top_cover_palmrest.glb'
        : isMiniSlope
          ? './models/top_cover_mini_slope.glb'
          : './models/top_cover_compact.glb'
      : partId === 'bottom_case'
        ? isPalm
          ? './models/case_bottom_palmrest.glb'
          : isMiniSlope
            ? './models/case_bottom_mini_slope.glb'
            : './models/case_bottom_compact.glb'
        : spec.modelUrl;

  const { scene } = useGLTF(modelUrl);

  // Auto-center the model's bounding box cleanly at origin!
  const centeredObj = useMemo(() => {
    const c = scene.clone(true);
    c.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        const m = obj as THREE.Mesh;
        m.castShadow = true;
        m.receiveShadow = true;
        if (m.material) m.material = (m.material as THREE.Material).clone();
        const std = m.material as THREE.MeshStandardMaterial;
        if (partId === 'top_cover' || partId === 'palm_lid') {
          std.color.set(colors.topCover);
          std.roughness = rough;
          std.metalness = met;
        } else if (partId === 'bottom_case') {
          std.color.set(colors.bottomCase);
          std.roughness = rough;
          std.metalness = met;
        } else if (partId === 'plate') {
          std.color.set(colors.plate);
        } else if (partId === 'mx_switch' && std.name === 'mx_stem') {
          std.color.set(colors.switchStem);
        } else if (partId === 'mx_switch' && std.name === 'mx_top') {
          std.transparent = true;
          std.opacity = 0.68;
        } else if (partId === 'keycaps') {
          const isClear = colors.keycapMaterial === 'clear';
          const isFrosted = colors.keycapMaterial === 'frosted';
          const isTrans = isClear || isFrosted;
          m.material = new THREE.MeshPhysicalMaterial({
            color: new THREE.Color(colors.keycapSpace),
            roughness: isClear ? 0.08 : isFrosted ? 0.34 : 0.44,
            metalness: 0.02,
            clearcoat: isClear ? 1.0 : isFrosted ? 0.35 : 0.0,
            clearcoatRoughness: isClear ? 0.06 : 0.25,
            transparent: isTrans,
            opacity: isClear ? 0.38 : isFrosted ? 0.60 : 1.0,
            depthWrite: !isTrans,
          });
        }
      }
    });
    const box = new THREE.Box3().setFromObject(c);
    const center = box.getCenter(new THREE.Vector3());
    c.position.sub(center);
    return c;
  }, [scene, partId, colors, rough, met]);

  if (partId === 'pcb') {
    return (
      <group rotation={[-Math.PI / 2, 0, 0]} scale={SCALE * 1.15} position={[0, 0.14, 0]}>
        <group position={[-66.75, 18.0, -0.8]}>
          <PcbMesh pcbMask={colors.pcbMask} />
        </group>
      </group>
    );
  }

  if (partId === 'top_cover' && (isPalm || edition === 'compact') && engraveResult && engraveResult.edition === edition) {
    return (
      <group rotation={[-Math.PI / 2, 0, 0]} scale={SCALE * 1.05} position={[0, 0.12, 0]}>
        <group position={[-66.75, isPalm ? 47.5 : 18.75, -11.5]}>
          <mesh geometry={engraveResult.topGeometry} castShadow receiveShadow>
            <meshStandardMaterial color={colors.topCover} roughness={rough} metalness={met} />
          </mesh>
          {colors.engraveUseAms && (
            <mesh geometry={engraveResult.infillGeometry}>
              <meshStandardMaterial color={colors.engraveInfill} roughness={0.40} metalness={0.05} />
            </mesh>
          )}
        </group>
      </group>
    );
  }

  if (partId === 'palm_lid' && engraveResult && engraveResult.edition === 'minislope') {
    return (
      <group rotation={[-Math.PI / 2, 0, 0]} scale={SCALE * 1.15} position={[0, 0.14, 0]}>
        <group position={[-66.75, 76.2, -10.5]}>
          <mesh geometry={engraveResult.topGeometry} castShadow receiveShadow>
            <meshStandardMaterial color={colors.topCover} roughness={rough} metalness={met} />
          </mesh>
          {colors.engraveUseAms && (
            <mesh geometry={engraveResult.infillGeometry}>
              <meshStandardMaterial color={colors.engraveInfill} roughness={0.40} metalness={0.05} />
            </mesh>
          )}
        </group>
      </group>
    );
  }

  if (partId === 'hardware') {
    return (
      <group rotation={[-Math.PI / 2, 0, 0]} scale={SCALE * 2.6} position={[0, 0.12, 0]}>
        <ScrewMesh position={[-16, 0, 3]} />
        <FootPadMesh position={[0, 0, 1]} />
        <CoinStack cx={18} cy={0} />
      </group>
    );
  }

  return (
    <group rotation={[-Math.PI / 2, 0, 0]} scale={SCALE * spec.inspectScale} position={[0, 0.16, 0]}>
      <primitive object={centeredObj} />
    </group>
  );
}

/** Smooth Camera Preset Controller */
function CameraRig({
  mode,
  edition,
  controlsRef,
  dragLocked,
}: {
  mode: AppMode;
  edition: Edition;
  controlsRef: React.RefObject<ComponentRef<typeof OrbitControls> | null>;
  dragLocked: boolean;
}) {
  const { camera, size } = useThree();
  const prevKey = useRef('');

  useEffect(() => {
    const isNarrow = size.width / Math.max(1, size.height) < 0.95;
    const key = `${mode}_${edition}_${isNarrow ? 'm' : 'd'}`;
    if (prevKey.current === key) return;
    prevKey.current = key;
    const mul = isNarrow ? 1.38 : 1.0;
    if (mode === 'solder') {
      camera.position.set(0.0, 1.85 * mul, 1.25 * mul);
    } else if (mode === 'inspect') {
      camera.position.set(1.0 * mul, 1.05 * mul, 1.40 * mul);
    } else if (mode === 'assembly') {
      camera.position.set(1.40 * mul, 1.75 * mul, 2.25 * mul);
    } else {
      camera.position.set(
        (edition === 'palmrest' ? 0.25 : edition === 'minislope' ? 0.24 : 0.18) * mul,
        (edition === 'palmrest' ? 1.92 : edition === 'minislope' ? 1.76 : 1.55) * mul,
        (edition === 'palmrest' ? 1.82 : edition === 'minislope' ? 1.70 : 1.45) * mul
      );
    }
    if (controlsRef.current) {
      controlsRef.current.target.set(0, mode === 'assembly' ? 0.22 : 0.1, 0);
      controlsRef.current.update();
    }
  }, [mode, edition, size.width, size.height, camera, controlsRef]);

  return (
    <OrbitControls
      ref={controlsRef}
      enabled={!dragLocked}
      enableDamping
      dampingFactor={0.07}
      minDistance={0.35}
      maxDistance={4.5}
      maxPolarAngle={mode === 'solder' || mode === 'inspect' ? Math.PI * 0.95 : Math.PI * 0.55}
    />
  );
}

export interface KeyboardSceneProps {
  mode: AppMode;
  edition: Edition;
  colors: ColorConfig;
  xray: boolean;
  assemblyRails: Record<AssemblyRailId, number>;
  solderRails: Record<SolderRailId, number>;
  solderFlipBack: boolean;
  inspectPart: PartId;
  activeRail: string | null;
  onHoverRail: (id: string | null) => void;
  onAssemblyRailChange: (id: AssemblyRailId, val: number) => void;
  onSolderRailChange: (id: SolderRailId, val: number) => void;
  engraveResult: EngraveBuildResult | null;
  engravePreview: EngravePreviewData | null;
  engravePlacement: EngravePlacement;
  isEngraveFresh: boolean;
  onEngravePlacementChange: (next: EngravePlacement) => void;
}

export function KeyboardScene({
  mode,
  edition,
  colors,
  xray,
  assemblyRails,
  solderRails,
  solderFlipBack,
  inspectPart,
  activeRail,
  onHoverRail,
  onAssemblyRailChange,
  onSolderRailChange,
  engraveResult,
  engravePreview,
  engravePlacement,
  isEngraveFresh,
  onEngravePlacementChange,
}: KeyboardSceneProps) {
  const controlsRef = useRef<ComponentRef<typeof OrbitControls> | null>(null);
  const [dragLocked, setDragLocked] = useState(false);

  return (
    <Canvas
      shadows
      dpr={[1, 2]}
      camera={{ position: [0, 1.55, 1.45], fov: 36, near: 0.02, far: 30 }}
      gl={{ antialias: true, preserveDrawingBuffer: true, toneMapping: THREE.ACESFilmicToneMapping, toneMappingExposure: 1.05 }}
      className="h-full w-full touch-none"
    >
      <color attach="background" args={['#0c0d10']} />

      {/* Clean Industrial Studio Lighting */}
      <ambientLight intensity={0.42} />
      <directionalLight
        position={[2.5, 4.2, 2.2]}
        intensity={1.35}
        castShadow
        shadow-mapSize={[1024, 1024]}
        shadow-bias={-0.0004}
      />
      <directionalLight position={[-2.4, 2.0, -1.8]} intensity={0.55} color="#cbd5e1" />
      <pointLight position={[0, -2.0, 0.5]} intensity={0.45} color="#94a3b8" />

      {/* Procedural Studio HDR Environment (zero external HDRI fetch!) */}
      <Environment resolution={256}>
        <Lightformer intensity={2.2} rotation-x={Math.PI / 2} position={[0, 4, 0]} scale={[8, 4, 1]} color="#ffffff" />
        <Lightformer intensity={1.1} rotation-y={Math.PI / 2} position={[-4, 1, 0]} scale={[6, 2, 1]} color="#dbeafe" />
        <Lightformer intensity={0.9} rotation-y={-Math.PI / 2} position={[4, 1, 0]} scale={[6, 2, 1]} color="#fef3c7" />
      </Environment>

      <React.Suspense fallback={null}>
        {(mode === 'studio' || mode === 'assembly') && (
          <FullKeyboardAssembly
            mode={mode}
            edition={edition}
            colors={colors}
            xray={xray}
            rails={assemblyRails}
            activeRail={activeRail}
            onHoverRail={onHoverRail}
            onRailChange={onAssemblyRailChange}
            onDragStateChange={setDragLocked}
            engraveResult={engraveResult}
            engravePreview={engravePreview}
            engravePlacement={engravePlacement}
            isEngraveFresh={isEngraveFresh}
            onEngravePlacementChange={onEngravePlacementChange}
          />
        )}
        {mode === 'solder' && (
          <SolderingStage
            colors={colors}
            solderFlipBack={solderFlipBack}
            solderRails={solderRails}
            activeRail={activeRail}
            onHoverRail={onHoverRail}
            onRailChange={onSolderRailChange}
            onDragStateChange={setDragLocked}
          />
        )}
        {mode === 'inspect' && (
          <PartInspectorStage
            partId={inspectPart}
            edition={edition}
            colors={colors}
            engraveResult={engraveResult}
          />
        )}
      </React.Suspense>

      {mode !== 'solder' && (
        <ContactShadows position={[0, -0.012, 0]} opacity={0.48} scale={3.8} blur={2.0} far={1.2} />
      )}

      <CameraRig mode={mode} edition={edition} controlsRef={controlsRef} dragLocked={dragLocked} />
    </Canvas>
  );
}

// Preload core models so mode switching is instantaneous
useGLTF.preload('./models/case_bottom_palmrest.glb');
useGLTF.preload('./models/top_cover_palmrest.glb');
useGLTF.preload('./models/case_bottom_mini_slope.glb');
useGLTF.preload('./models/top_cover_mini_slope.glb');
useGLTF.preload('./models/palm_slope_lid.glb');
useGLTF.preload('./models/plate.glb');
useGLTF.preload('./models/pcb_v2.glb');
useGLTF.preload('./models/rp2040_zero.glb');
useGLTF.preload('./models/kailh_1511.glb');
useGLTF.preload('./models/stab_2u.glb');
useGLTF.preload('./models/esc_switch.glb');
useGLTF.preload('./models/mx_switch.glb');
