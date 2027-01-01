import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type * as opentype from 'opentype.js';
import type {
  AppMode,
  AssemblyRailId,
  ColorConfig,
  Edition,
  EngraveConfig,
  EngravePlacement,
  PartId,
  SolderRailId,
} from './types';
import { ASSEMBLY_RAILS, DEFAULT_COLORS, SOLDER_RAILS } from './data/parts';
import {
  clampEngraveCenter,
  defaultPlacementForZone,
  defaultPlacementsByEdition,
  fitRotatedTextToZone,
  getZoneSpec,
} from './data/engraveZones';
import {
  buildEngravePreview,
  buildEngravedTopCover,
  engraveFingerprint,
  parseCustomFont,
  type EngraveBuildResult,
  type EngravePreviewData,
} from './lib/engraver';
import { TopBar } from './components/TopBar';
import { Sidebar } from './components/Sidebar';
import { BottomTrackBar } from './components/BottomTrackBar';
import { KeyboardScene } from './components/KeyboardScene';

function initialAssemblyRails(): Record<AssemblyRailId, number> {
  return {
    keycaps: 0,
    top_cover: 0,
    palm_lid: 0,
    switches: 0,
    plate: 0,
    screws: 0,
    pcb_unit: 0,
    coins: 0,
    feet: 0,
  };
}

function initialSolderRails(): Record<SolderRailId, number> {
  return {
    rp2040: 0.55,
    esc_switch: 0.45,
    kailh_sockets: 0.40,
    stabilizers: 0.60,
  };
}

function loadInitialColorsFromHash(): {
  edition: Edition;
  colors: ColorConfig;
  engraveText: string;
  engraveSize?: number;
  placements: Record<Edition, EngravePlacement>;
  hasCustomPos: boolean;
} {
  const placements = defaultPlacementsByEdition();
  try {
    const params = new URLSearchParams(window.location.hash.replace(/^#/, ''));
    const rawEd = params.get('ed');
    const ed: Edition = rawEd === 'compact' ? 'compact' : rawEd === 'minislope' ? 'minislope' : 'palmrest';
    const colors: ColorConfig = { ...DEFAULT_COLORS };
    const hexKeys: (keyof ColorConfig)[] = [
      'topCover', 'bottomCase', 'plate', 'pcbMask', 'switchStem',
      'keycapAlpha', 'keycapMod', 'keycapSpace', 'engraveInfill',
    ];
    for (const k of hexKeys) {
      const v = params.get(k);
      if (v && /^#[0-9a-fA-F]{6}$/.test(v)) {
        (colors as unknown as Record<string, string>)[k] = v;
      }
    }
    const fin = params.get('finish');
    if (fin === 'matte' || fin === 'cf' || fin === 'satin') colors.finish = fin;
    const km = params.get('km');
    if (km === 'pbt' || km === 'frosted' || km === 'clear') colors.keycapMaterial = km;
    if (params.get('ams') === '1') colors.engraveUseAms = true;
    const engraveText = params.get('txt') || '';
    const rawSz = params.get('es');
    const engraveSize = rawSz && Number.isFinite(parseFloat(rawSz)) ? parseFloat(rawSz) : undefined;

    let hasCustomPos = false;
    const ez = params.get('ez');
    const ex = params.get('ex');
    const ey = params.get('ey');
    const er = params.get('er');
    if (ez || ex || ey || er) {
      const zone = getZoneSpec(ed, ez || undefined);
      const base = defaultPlacementForZone(ed, zone.id);
      const px = ex !== null && Number.isFinite(parseFloat(ex)) ? parseFloat(ex) : base.posX;
      const py = ey !== null && Number.isFinite(parseFloat(ey)) ? parseFloat(ey) : base.posY;
      const pr = er !== null && Number.isFinite(parseFloat(er)) ? Math.max(-180, Math.min(180, parseFloat(er))) : base.rotDeg;
      placements[ed] = { zoneId: zone.id, posX: px, posY: py, rotDeg: pr };
      hasCustomPos = true;
    }

    return { edition: ed, colors, engraveText, engraveSize, placements, hasCustomPos };
  } catch {
    return { edition: 'palmrest', colors: { ...DEFAULT_COLORS }, engraveText: '', placements, hasCustomPos: false };
  }
}

export function App() {
  const init = useMemo(() => loadInitialColorsFromHash(), []);
  const [mode, setMode] = useState<AppMode>('studio');
  const [edition, setEdition] = useState<Edition>(init.edition);
  const [colors, setColors] = useState<ColorConfig>(init.colors);
  const [xray, setXray] = useState(false);

  const [assemblyRails, setAssemblyRails] = useState<Record<AssemblyRailId, number>>(initialAssemblyRails);
  const [assemblyMaster, setAssemblyMaster] = useState(0);

  const [solderRails, setSolderRails] = useState<Record<SolderRailId, number>>(initialSolderRails);
  const [solderMaster, setSolderMaster] = useState(0.5);
  const [solderFlipBack, setSolderFlipBack] = useState(false);

  const [inspectPart, setInspectPart] = useState<PartId>('rp2040');
  const [activeRail, setActiveRail] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  // Browser 60 FPS Preview + WASM Engraving State (all 3 editions!)
  const [engrave, setEngrave] = useState<EngraveConfig>({
    text: init.engraveText,
    sizeMm: init.engraveSize ?? 7.0,
    depthMm: 0.40,
    fontSource: 'latin',
  });
  const [placements, setPlacements] = useState<Record<Edition, EngravePlacement>>(init.placements);
  const userTouchedPosRef = useRef<Record<Edition, boolean>>({
    palmrest: init.hasCustomPos && init.edition === 'palmrest',
    minislope: init.hasCustomPos && init.edition === 'minislope',
    compact: init.hasCustomPos && init.edition === 'compact',
  });
  const [customFont, setCustomFont] = useState<opentype.Font | null>(null);
  const [engravePreview, setEngravePreview] = useState<EngravePreviewData | null>(null);
  const [engraveBusy, setEngraveBusy] = useState(false);
  const [engraveStatus, setEngraveStatus] = useState<string | null>(null);
  const [engraveError, setEngraveError] = useState<string | null>(null);
  // Independent baked WASM results per edition so switching editions never leaks meshes!
  const [engraveResults, setEngraveResults] = useState<Partial<Record<Edition, EngraveBuildResult>>>({});

  const activePlacement = placements[edition];
  const fontKey = engrave.customFontName || 'builtin';
  const currentFingerprint = useMemo(
    () => engraveFingerprint(edition, engrave.text, engrave.sizeMm, engrave.depthMm, activePlacement, fontKey),
    [edition, engrave.text, engrave.sizeMm, engrave.depthMm, activePlacement, fontKey]
  );

  const activeEngraveResult: EngraveBuildResult | null = engraveResults[edition] ?? null;
  const isEngraveFresh = Boolean(
    activeEngraveResult && engrave.text.trim() && activeEngraveResult.fingerprint === currentFingerprint
  );

  // Stage 1: 60 FPS Live Vector Preview Texture (rebuilds in <3ms when text/size/font changes!)
  useEffect(() => {
    const clean = engrave.text.trim();
    if (!clean) {
      setEngravePreview((prev) => {
        prev?.texture.dispose();
        return null;
      });
      return;
    }

    let cancelled = false;
    const timer = setTimeout(async () => {
      try {
        const res = await buildEngravePreview(clean, {
          sizeMm: engrave.sizeMm,
          customFont,
          onProgress: (msg) => {
            if (!cancelled) setEngraveStatus(msg);
          },
        });
        if (cancelled) {
          res?.texture.dispose();
          return;
        }
        setEngraveStatus(null);
        setEngraveError(null);
        setEngravePreview((prev) => {
          prev?.texture.dispose();
          return res;
        });

        // Clamp (or default-anchor on untouched editions) whenever real glyph dimensions update!
        if (res) {
          setPlacements((prev) => {
            const next = { ...prev };
            (['palmrest', 'minislope', 'compact'] as Edition[]).forEach((ed) => {
              const cur = prev[ed];
              const zone = getZoneSpec(ed, cur.zoneId);
              if (!userTouchedPosRef.current[ed]) {
                next[ed] = defaultPlacementForZone(ed, zone.id, res.rawWidthMm, res.rawHeightMm);
              } else {
                const { fitW, fitH } = fitRotatedTextToZone(zone, res.rawWidthMm, res.rawHeightMm, cur.rotDeg);
                const c = clampEngraveCenter(zone, fitW, fitH, cur.posX, cur.posY);
                next[ed] = { ...cur, posX: c.posX, posY: c.posY };
              }
            });
            return next;
          });
        }
      } catch (err) {
        if (!cancelled) {
          setEngraveStatus(null);
          setEngraveError(err instanceof Error ? err.message : String(err));
        }
      }
    }, 65);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [engrave.text, engrave.sizeMm, customFont]);

  // Dispose GPU geometries & textures cleanly on unmount
  useEffect(() => {
    return () => {
      Object.values(engraveResults).forEach((r) => {
        r?.topGeometry.dispose();
        r?.infillGeometry.dispose();
      });
      engravePreview?.texture.dispose();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleColorsChange = useCallback((patch: Partial<ColorConfig>) => {
    setColors((prev) => ({ ...prev, ...patch }));
  }, []);

  const handleEngraveChange = useCallback((patch: Partial<EngraveConfig>) => {
    setEngrave((prev) => {
      const next = { ...prev, ...patch };
      if (patch.text !== undefined) {
        const hasCjk = Array.from(patch.text).some((c) => c.charCodeAt(0) > 0x2e80);
        if (hasCjk && prev.sizeMm < 8.5) next.sizeMm = 9.0;
      }
      return next;
    });
  }, []);

  const handlePlacementChange = useCallback(
    (next: EngravePlacement) => {
      userTouchedPosRef.current[edition] = true;
      const zone = getZoneSpec(edition, next.zoneId);
      const rawW = engravePreview?.rawWidthMm ?? 42;
      const rawH = engravePreview?.rawHeightMm ?? engrave.sizeMm;
      const { fitW, fitH } = fitRotatedTextToZone(zone, rawW, rawH, next.rotDeg);
      const c = clampEngraveCenter(zone, fitW, fitH, next.posX, next.posY);
      setPlacements((prev) => ({
        ...prev,
        [edition]: { zoneId: zone.id, posX: c.posX, posY: c.posY, rotDeg: next.rotDeg },
      }));
    },
    [edition, engravePreview, engrave.sizeMm]
  );

  const handleZoneChange = useCallback(
    (zoneId: string) => {
      userTouchedPosRef.current[edition] = true;
      const rawW = engravePreview?.rawWidthMm ?? 42;
      const rawH = engravePreview?.rawHeightMm ?? engrave.sizeMm;
      const placed = defaultPlacementForZone(edition, zoneId, rawW, rawH);
      setPlacements((prev) => ({ ...prev, [edition]: placed }));
    },
    [edition, engravePreview, engrave.sizeMm]
  );

  const handleAssemblyMaster = useCallback((val: number) => {
    setAssemblyMaster(val);
    const next = { ...initialAssemblyRails() };
    for (const r of ASSEMBLY_RAILS) {
      const [s, e] = r.masterWindow;
      const t = Math.max(0, Math.min(1, (val - s) / Math.max(0.001, e - s)));
      next[r.id] = t * t * (3 - 2 * t);
    }
    setAssemblyRails(next);
  }, []);

  const handleSolderMaster = useCallback((val: number) => {
    setSolderMaster(val);
    const next = { ...initialSolderRails() };
    for (const r of SOLDER_RAILS) {
      const [s, e] = r.masterWindow;
      const t = Math.max(0, Math.min(1, (val - s) / Math.max(0.001, e - s)));
      next[r.id] = t * t * (3 - 2 * t);
    }
    setSolderRails(next);
  }, []);

  const handleBuildEngrave = useCallback(async () => {
    if (!engrave.text.trim()) return;
    const targetEd = edition;
    const targetPlacement = placements[targetEd];
    setEngraveBusy(true);
    setEngraveError(null);
    setEngraveStatus('正在准备 3D 雕刻引擎...');
    try {
      const res = await buildEngravedTopCover(targetEd, engrave.text, {
        sizeMm: engrave.sizeMm,
        depthMm: engrave.depthMm,
        placement: targetPlacement,
        fontKey,
        customFont,
        onProgress: (msg) => setEngraveStatus(msg),
      });
      setEngraveResults((prev) => {
        prev[targetEd]?.topGeometry.dispose();
        prev[targetEd]?.infillGeometry.dispose();
        return { ...prev, [targetEd]: res };
      });
      // Sync exact clamped placement back so fingerprint matches 100%
      setPlacements((prev) => ({ ...prev, [targetEd]: res.placement }));
      setEngraveStatus(null);
    } catch (err) {
      setEngraveError(err instanceof Error ? err.message : String(err));
      setEngraveStatus(null);
    } finally {
      setEngraveBusy(false);
    }
  }, [edition, engrave, placements, fontKey, customFont]);

  const handleClearEngrave = useCallback(() => {
    setEngrave((prev) => ({ ...prev, text: '' }));
    setEngraveResults((prev) => {
      Object.values(prev).forEach((r) => {
        r?.topGeometry.dispose();
        r?.infillGeometry.dispose();
      });
      return {};
    });
    userTouchedPosRef.current = { palmrest: false, minislope: false, compact: false };
    setPlacements(defaultPlacementsByEdition());
    setEngraveError(null);
    setEngraveStatus(null);
  }, []);

  const handleUploadFont = useCallback(async (file: File) => {
    try {
      const buf = await file.arrayBuffer();
      const font = parseCustomFont(buf);
      setCustomFont(font);
      setEngrave((prev) => ({ ...prev, fontSource: 'custom', customFontName: file.name }));
      setEngraveError(null);
    } catch (err) {
      setEngraveError(`字体解析失败：${err instanceof Error ? err.message : String(err)}`);
    }
  }, []);

  const handleDownloadEngravedStl = useCallback(() => {
    if (!activeEngraveResult) return;
    const url = URL.createObjectURL(activeEngraveResult.stlBlob);
    const a = document.createElement('a');
    const safeName = engrave.text.trim().replace(/[^a-zA-Z0-9\u4e00-\u9fa5_-]+/g, '_') || 'custom';
    const prefix =
      activeEngraveResult.edition === 'minislope'
        ? 'palm_slope_lid'
        : activeEngraveResult.edition === 'compact'
          ? 'top_cover_pla'
          : 'top_cover_palmrest';
    a.href = url;
    a.download = `${prefix}_${safeName}.stl`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }, [activeEngraveResult, engrave.text]);

  const handleCopyShare = useCallback(() => {
    const params = new URLSearchParams();
    params.set('ed', edition);
    params.set('topCover', colors.topCover);
    params.set('bottomCase', colors.bottomCase);
    params.set('plate', colors.plate);
    params.set('pcbMask', colors.pcbMask);
    params.set('switchStem', colors.switchStem);
    params.set('keycapAlpha', colors.keycapAlpha);
    params.set('keycapMod', colors.keycapMod);
    params.set('keycapSpace', colors.keycapSpace);
    params.set('engraveInfill', colors.engraveInfill);
    params.set('finish', colors.finish);
    params.set('km', colors.keycapMaterial);
    if (colors.engraveUseAms) params.set('ams', '1');
    if (engrave.text.trim()) {
      params.set('txt', engrave.text.trim());
      params.set('es', engrave.sizeMm.toFixed(1));
      params.set('ez', activePlacement.zoneId);
      params.set('ex', activePlacement.posX.toFixed(1));
      params.set('ey', activePlacement.posY.toFixed(1));
      if (Math.round(activePlacement.rotDeg) !== 0) params.set('er', String(Math.round(activePlacement.rotDeg)));
    }
    const shareUrl = `${window.location.origin}${window.location.pathname}#${params.toString()}`;
    window.history.replaceState(null, '', `#${params.toString()}`);
    navigator.clipboard?.writeText(shareUrl).catch(() => {});
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }, [edition, colors, engrave.text, engrave.sizeMm, activePlacement]);

  const handleModeChange = useCallback(
    (nextMode: AppMode) => {
      setMode(nextMode);
      setActiveRail(null);
      if (nextMode === 'studio') {
        handleAssemblyMaster(0);
      } else if (nextMode === 'assembly' && assemblyMaster < 0.05) {
        handleAssemblyMaster(0.55);
      }
    },
    [assemblyMaster, handleAssemblyMaster]
  );

  return (
    <div className="flex h-full w-full flex-col bg-zinc-950 text-zinc-100">
      <TopBar
        mode={mode}
        onModeChange={handleModeChange}
        edition={edition}
        onEditionChange={setEdition}
        xray={xray}
        onXrayToggle={() => setXray((x) => !x)}
        copied={copied}
        onCopyShare={handleCopyShare}
      />

      <main className="flex min-h-0 flex-1 flex-col md:flex-row">
        <div className="flex h-[48dvh] md:h-auto md:flex-1 flex-col min-w-0 bg-[#0c0d10]">
          <div className="relative flex-1 min-h-0">
            <KeyboardScene
              mode={mode}
              edition={edition}
              colors={colors}
              xray={xray}
              assemblyRails={assemblyRails}
              solderRails={solderRails}
              solderFlipBack={solderFlipBack}
              inspectPart={inspectPart}
              activeRail={activeRail}
              onHoverRail={setActiveRail}
              onAssemblyRailChange={(id, val) => setAssemblyRails((prev) => ({ ...prev, [id]: val }))}
              onSolderRailChange={(id, val) => setSolderRails((prev) => ({ ...prev, [id]: val }))}
              engraveResult={activeEngraveResult}
              engravePreview={engravePreview}
              engravePlacement={activePlacement}
              isEngraveFresh={isEngraveFresh}
              onEngravePlacementChange={handlePlacementChange}
            />
          </div>

          <BottomTrackBar
            mode={mode}
            masterProgress={mode === 'solder' ? solderMaster : assemblyMaster}
            onMasterChange={mode === 'solder' ? handleSolderMaster : handleAssemblyMaster}
            activeRail={activeRail}
          />
        </div>

        <Sidebar
          mode={mode}
          edition={edition}
          onEditionChange={setEdition}
          colors={colors}
          onColorsChange={handleColorsChange}
          engrave={engrave}
          onEngraveChange={handleEngraveChange}
          engravePlacement={activePlacement}
          onEngravePlacementChange={handlePlacementChange}
          onEngraveZoneChange={handleZoneChange}
          engravePreview={engravePreview}
          isEngraveFresh={isEngraveFresh}
          engraveStatus={engraveStatus}
          engraveError={engraveError}
          engraveBusy={engraveBusy}
          engraveResult={activeEngraveResult}
          onBuildEngrave={handleBuildEngrave}
          onClearEngrave={handleClearEngrave}
          onUploadFont={handleUploadFont}
          onDownloadEngravedStl={handleDownloadEngravedStl}
          assemblyRails={assemblyRails}
          onAssemblyRailChange={(id, val) => setAssemblyRails((prev) => ({ ...prev, [id]: val }))}
          solderRails={solderRails}
          onSolderRailChange={(id, val) => setSolderRails((prev) => ({ ...prev, [id]: val }))}
          solderFlipBack={solderFlipBack}
          onSolderFlipToggle={() => setSolderFlipBack((f) => !f)}
          inspectPart={inspectPart}
          onInspectPartChange={setInspectPart}
          activeRail={activeRail}
        />
      </main>
    </div>
  );
}
export default App;
