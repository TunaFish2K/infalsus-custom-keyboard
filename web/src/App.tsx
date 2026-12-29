import { useCallback, useEffect, useState } from 'react';
import type * as opentype from 'opentype.js';
import type {
  AppMode,
  AssemblyRailId,
  ColorConfig,
  Edition,
  EngraveConfig,
  EngraveEdition,
  PartId,
  SolderRailId,
} from './types';
import { ASSEMBLY_RAILS, DEFAULT_COLORS, SOLDER_RAILS } from './data/parts';
import {
  buildEngravedTopCover,
  parseCustomFont,
  type EngraveBuildResult,
} from './lib/engraver';
import { TopBar } from './components/TopBar';
import { Sidebar } from './components/Sidebar';
import { BottomTrackBar } from './components/BottomTrackBar';
import { KeyboardScene } from './components/KeyboardScene';

function initialAssemblyRails(): Record<AssemblyRailId, number> {
  return {
    keycaps: 0,
    top_cover: 0,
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

function loadInitialColorsFromHash(): { edition: Edition; colors: ColorConfig; engraveText: string } {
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
    return { edition: ed, colors, engraveText };
  } catch {
    return { edition: 'palmrest', colors: { ...DEFAULT_COLORS }, engraveText: '' };
  }
}

export function App() {
  const init = loadInitialColorsFromHash();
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

  // Browser WASM Engraving State
  const [engrave, setEngrave] = useState<EngraveConfig>({
    text: init.engraveText,
    sizeMm: 7.0,
    depthMm: 0.40,
    fontSource: 'latin',
  });
  const [customFont, setCustomFont] = useState<opentype.Font | null>(null);
  const [engraveBusy, setEngraveBusy] = useState(false);
  const [engraveStatus, setEngraveStatus] = useState<string | null>(null);
  const [engraveError, setEngraveError] = useState<string | null>(null);
  // Keep independent engraved geometries per engravable edition so switching palmrest <-> minislope never leaks meshes!
  const [engraveResults, setEngraveResults] = useState<Partial<Record<EngraveEdition, EngraveBuildResult>>>({});

  const activeEngraveResult: EngraveBuildResult | null =
    edition === 'palmrest' || edition === 'minislope' ? engraveResults[edition] ?? null : null;

  // Dispose old GPU geometries cleanly on unmount
  useEffect(() => {
    return () => {
      Object.values(engraveResults).forEach((r) => {
        r?.topGeometry.dispose();
        r?.infillGeometry.dispose();
      });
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

  const handleAssemblyMaster = useCallback((val: number) => {
    setAssemblyMaster(val);
    const next = { ...initialAssemblyRails() };
    for (const r of ASSEMBLY_RAILS) {
      const [s, e] = r.masterWindow;
      const t = Math.max(0, Math.min(1, (val - s) / Math.max(0.001, e - s)));
      // Smooth ease-in-out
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
    if (!engrave.text.trim() || (edition !== 'palmrest' && edition !== 'minislope')) return;
    const targetEd: EngraveEdition = edition;
    setEngraveBusy(true);
    setEngraveError(null);
    setEngraveStatus('正在准备 3D 雕刻引擎...');
    try {
      const res = await buildEngravedTopCover(targetEd, engrave.text, {
        sizeMm: engrave.sizeMm,
        depthMm: targetEd === 'minislope' ? Math.max(0.45, engrave.depthMm) : engrave.depthMm,
        customFont,
        onProgress: (msg) => setEngraveStatus(msg),
      });
      setEngraveResults((prev) => {
        prev[targetEd]?.topGeometry.dispose();
        prev[targetEd]?.infillGeometry.dispose();
        return { ...prev, [targetEd]: res };
      });
      setEngraveStatus(null);
    } catch (err) {
      setEngraveError(err instanceof Error ? err.message : String(err));
      setEngraveStatus(null);
    } finally {
      setEngraveBusy(false);
    }
  }, [edition, engrave, customFont]);

  const handleClearEngrave = useCallback(() => {
    if (edition === 'palmrest' || edition === 'minislope') {
      const targetEd: EngraveEdition = edition;
      setEngraveResults((prev) => {
        prev[targetEd]?.topGeometry.dispose();
        prev[targetEd]?.infillGeometry.dispose();
        const next = { ...prev };
        delete next[targetEd];
        return next;
      });
    }
    setEngraveError(null);
    setEngraveStatus(null);
  }, [edition]);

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
    const prefix = activeEngraveResult.edition === 'minislope' ? 'top_cover_mini_slope' : 'top_cover_palmrest';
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
    if (engrave.text.trim()) params.set('txt', engrave.text.trim());
    const shareUrl = `${window.location.origin}${window.location.pathname}#${params.toString()}`;
    window.history.replaceState(null, '', `#${params.toString()}`);
    navigator.clipboard?.writeText(shareUrl).catch(() => {});
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }, [edition, colors, engrave.text]);

  // Auto-open slight explosion when entering assembly mode from 0% so rails are immediately discoverable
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

      {/* Responsive Workspace: Desktop = left canvas + right sidebar; Mobile = top 48dvh canvas + bottom scrollable deck (ZERO floating overlays!) */}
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
