import React, { useRef } from 'react';
import {
  Download,
  FlipVertical2,
  Loader2,
  RotateCcw,
  Sparkles,
  Upload,
  CheckCircle2,
  AlertCircle,
  SlidersHorizontal,
} from 'lucide-react';
import type {
  AppMode,
  AssemblyRailId,
  ColorConfig,
  Edition,
  EngraveConfig,
  FinishStyle,
  KeycapMaterial,
  PartId,
  SolderRailId,
} from '../types';
import {
  ASSEMBLY_RAILS,
  COLOR_PRESETS,
  PART_CATALOG,
  PART_LIST,
  PCB_SWATCHES,
  SOLDER_RAILS,
  SWITCH_SWATCHES,
} from '../data/parts';
import type { EngraveBuildResult } from '../lib/engraver';

interface SidebarProps {
  mode: AppMode;
  edition: Edition;
  onEditionChange: (e: Edition) => void;
  colors: ColorConfig;
  onColorsChange: (patch: Partial<ColorConfig>) => void;
  engrave: EngraveConfig;
  onEngraveChange: (patch: Partial<EngraveConfig>) => void;
  engraveStatus: string | null;
  engraveError: string | null;
  engraveBusy: boolean;
  engraveResult: EngraveBuildResult | null;
  onBuildEngrave: () => void;
  onClearEngrave: () => void;
  onUploadFont: (file: File) => void;
  onDownloadEngravedStl: () => void;
  assemblyRails: Record<AssemblyRailId, number>;
  onAssemblyRailChange: (id: AssemblyRailId, val: number) => void;
  solderRails: Record<SolderRailId, number>;
  onSolderRailChange: (id: SolderRailId, val: number) => void;
  solderFlipBack: boolean;
  onSolderFlipToggle: () => void;
  inspectPart: PartId;
  onInspectPartChange: (p: PartId) => void;
  activeRail: string | null;
}

function ColorRow({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (hex: string) => void;
}) {
  return (
    <label className="flex items-center justify-between rounded-lg border border-zinc-800/80 bg-zinc-900/60 px-2.5 py-1.5 text-xs hover:border-zinc-700 cursor-pointer">
      <span className="text-zinc-300">{label}</span>
      <div className="flex items-center gap-2">
        <span className="font-mono text-[11px] uppercase text-zinc-500">{value}</span>
        <input
          type="color"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className="h-5 w-6 cursor-pointer rounded border-0 bg-transparent p-0"
        />
      </div>
    </label>
  );
}

export function Sidebar({
  mode,
  edition,
  onEditionChange,
  colors,
  onColorsChange,
  engrave,
  onEngraveChange,
  engraveStatus,
  engraveError,
  engraveBusy,
  engraveResult,
  onBuildEngrave,
  onClearEngrave,
  onUploadFont,
  onDownloadEngravedStl,
  assemblyRails,
  onAssemblyRailChange,
  solderRails,
  onSolderRailChange,
  solderFlipBack,
  onSolderFlipToggle,
  inspectPart,
  onInspectPartChange,
  activeRail,
}: SidebarProps) {
  const fileRef = useRef<HTMLInputElement>(null);

  return (
    <aside className="flex w-full md:w-[340px] lg:w-[360px] shrink-0 flex-col border-t md:border-t-0 md:border-l border-zinc-800/90 bg-zinc-950 overflow-y-auto">
      <div className="p-4 space-y-5">
        {/* Mobile edition switcher */}
        {(mode === 'studio' || mode === 'assembly' || mode === 'inspect') && (
          <div className="flex md:hidden items-center justify-between rounded-lg border border-zinc-800 bg-zinc-900 p-1 text-xs">
            <button
              onClick={() => onEditionChange('palmrest')}
              className={`flex-1 rounded py-1 transition-colors ${
                edition === 'palmrest' ? 'bg-zinc-100 text-zinc-950 font-medium' : 'text-zinc-400'
              }`}
            >
              一体掌托
            </button>
            <button
              onClick={() => onEditionChange('minislope')}
              className={`flex-1 rounded py-1 transition-colors ${
                edition === 'minislope' ? 'bg-zinc-100 text-zinc-950 font-medium' : 'text-zinc-400'
              }`}
            >
              16.5° 小掌托
            </button>
            <button
              onClick={() => onEditionChange('compact')}
              className={`flex-1 rounded py-1 transition-colors ${
                edition === 'compact' ? 'bg-zinc-100 text-zinc-950 font-medium' : 'text-zinc-400'
              }`}
            >
              紧凑版
            </button>
          </div>
        )}

        {/* ==================== MODE 1: STUDIO (COLORWAY + WASM ENGRAVING) ==================== */}
        {mode === 'studio' && (
          <>
            {/* Curated Colorway Presets */}
            <section className="space-y-2.5">
              <div className="flex items-center justify-between">
                <h2 className="text-xs font-semibold uppercase tracking-wider text-zinc-400">快捷配色方案</h2>
                <span className="text-[11px] text-zinc-500">点击即换</span>
              </div>
              <div className="grid grid-cols-2 gap-1.5">
                {COLOR_PRESETS.map((p) => (
                  <button
                    key={p.name}
                    onClick={() => onColorsChange(p.colors)}
                    className="flex items-center gap-2 rounded-lg border border-zinc-800 bg-zinc-900/70 px-2.5 py-2 text-left text-xs text-zinc-200 hover:border-zinc-600 transition-colors"
                  >
                    <div className="flex -space-x-1 shrink-0">
                      {p.swatch.map((s, idx) => (
                        <span
                          key={idx}
                          className="h-3.5 w-3.5 rounded-full border border-zinc-950"
                          style={{ backgroundColor: s }}
                        />
                      ))}
                    </div>
                    <span className="truncate">{p.name}</span>
                  </button>
                ))}
              </div>
            </section>

            {/* Module Color Controls */}
            <section className="space-y-2">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-zinc-400">模块独立调色</h2>
              <div className="space-y-1.5">
                <ColorRow label="上盖外壳" value={colors.topCover} onChange={(v) => onColorsChange({ topCover: v })} />
                <ColorRow label="底壳" value={colors.bottomCase} onChange={(v) => onColorsChange({ bottomCase: v })} />
                <ColorRow label="6 支柱定位板" value={colors.plate} onChange={(v) => onColorsChange({ plate: v })} />
                <ColorRow label="ASDF 字母键帽" value={colors.keycapAlpha} onChange={(v) => onColorsChange({ keycapAlpha: v })} />
                <ColorRow label="2.25u LShift" value={colors.keycapMod} onChange={(v) => onColorsChange({ keycapMod: v })} />
                <ColorRow label="2.75u 凸面空格" value={colors.keycapSpace} onChange={(v) => onColorsChange({ keycapSpace: v })} />
              </div>

              {/* Keycap Material (Opaque PBT / Frosted PC / Crystal Clear PC) */}
              <div className="pt-1 space-y-1.5">
                <span className="text-[11px] text-zinc-400">键帽材质（支持透明 PC 透轴心）</span>
                <div className="grid grid-cols-3 gap-1.5 text-xs">
                  {(
                    [
                      ['pbt', 'PBT 实色'],
                      ['frosted', 'PC 雾透'],
                      ['clear', '高透水晶'],
                    ] as [KeycapMaterial, string][]
                  ).map(([id, lbl]) => (
                    <button
                      key={id}
                      onClick={() => onColorsChange({ keycapMaterial: id })}
                      className={`rounded-lg border py-1.5 transition-colors ${
                        colors.keycapMaterial === id
                          ? 'border-zinc-200 bg-zinc-100 text-zinc-950 font-medium'
                          : 'border-zinc-800 bg-zinc-900 text-zinc-400 hover:text-zinc-200'
                      }`}
                    >
                      {lbl}
                    </button>
                  ))}
                </div>
              </div>

              {/* Shell Finish */}
              <div className="pt-1 space-y-1.5">
                <span className="text-[11px] text-zinc-400">外壳表面质感</span>
                <div className="grid grid-cols-3 gap-1.5 text-xs">
                  {(
                    [
                      ['matte', '哑光 PETG'],
                      ['cf', '碳纤磨砂'],
                      ['satin', '丝缎光面'],
                    ] as [FinishStyle, string][]
                  ).map(([id, lbl]) => (
                    <button
                      key={id}
                      onClick={() => onColorsChange({ finish: id })}
                      className={`rounded-lg border py-1.5 transition-colors ${
                        colors.finish === id
                          ? 'border-zinc-200 bg-zinc-100 text-zinc-950 font-medium'
                          : 'border-zinc-800 bg-zinc-900 text-zinc-400 hover:text-zinc-200'
                      }`}
                    >
                      {lbl}
                    </button>
                  ))}
                </div>
              </div>

              {/* PCB Soldermask Swatches */}
              <div className="pt-1 space-y-1.5">
                <span className="text-[11px] text-zinc-400">嘉立创 PCB 阻焊色（全色免费）</span>
                <div className="flex flex-wrap gap-1.5">
                  {PCB_SWATCHES.map((s) => (
                    <button
                      key={s.name}
                      onClick={() => onColorsChange({ pcbMask: s.hex })}
                      title={s.name}
                      className={`flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-[11px] transition-colors ${
                        colors.pcbMask === s.hex
                          ? 'border-zinc-200 bg-zinc-800 text-zinc-100'
                          : 'border-zinc-800 bg-zinc-900 text-zinc-400 hover:border-zinc-700'
                      }`}
                    >
                      <span className="h-2.5 w-2.5 rounded-full border border-white/20" style={{ backgroundColor: s.hex }} />
                      {s.name}
                    </button>
                  ))}
                </div>
              </div>

              {/* Switch Stem Swatches */}
              <div className="pt-1 space-y-1.5">
                <span className="text-[11px] text-zinc-400">MX 机械轴心颜色</span>
                <div className="flex flex-wrap gap-1.5">
                  {SWITCH_SWATCHES.map((s) => (
                    <button
                      key={s.name}
                      onClick={() => onColorsChange({ switchStem: s.hex })}
                      className={`flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-[11px] transition-colors ${
                        colors.switchStem === s.hex
                          ? 'border-zinc-200 bg-zinc-800 text-zinc-100'
                          : 'border-zinc-800 bg-zinc-900 text-zinc-400 hover:border-zinc-700'
                      }`}
                    >
                      <span className="h-2.5 w-2.5 rounded-full border border-white/20" style={{ backgroundColor: s.hex }} />
                      {s.name}
                    </button>
                  ))}
                </div>
              </div>
            </section>

            {/* Browser WASM Top-Cover Name Engraving + Direct STL Export (Palm-Rest & Mini-Slope!) */}
            <section className="space-y-3 rounded-xl border border-zinc-800 bg-zinc-900/50 p-3.5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5">
                  <Sparkles className="h-3.5 w-3.5 text-sky-400" />
                  <h2 className="text-xs font-semibold text-zinc-100">
                    {edition === 'minislope' ? '16.5° PEI 掌缘盖刻字 · 在线出 STL' : '掌托右下角名字雕刻 · 在线出 STL'}
                  </h2>
                </div>
                <span className="rounded bg-sky-500/15 px-1.5 py-0.5 font-mono text-[10px] text-sky-300">WASM</span>
              </div>

              {edition === 'compact' ? (
                <div className="space-y-2 text-xs text-zinc-400">
                  <p>名字雕刻支持「一体掌托版（右下角 PEI 平面）」与「16.5° 小掌托版（翻扣 PEI 掌缘盖右下角）」，请先切换版本体验实时 3D 布尔雕刻。</p>
                  <div className="grid grid-cols-2 gap-1.5">
                    <button
                      onClick={() => onEditionChange('palmrest')}
                      className="rounded-lg bg-zinc-800 py-1.5 text-zinc-100 hover:bg-zinc-700"
                    >
                      切至掌托版
                    </button>
                    <button
                      onClick={() => onEditionChange('minislope')}
                      className="rounded-lg bg-zinc-800 py-1.5 text-zinc-100 hover:bg-zinc-700"
                    >
                      切至 16.5° 小掌托
                    </button>
                  </div>
                </div>
              ) : (
                <>
                  <div className="space-y-1.5">
                    <input
                      type="text"
                      value={engrave.text}
                      onChange={(e) => onEngraveChange({ text: e.target.value })}
                      placeholder="输入英文、数字或中文，如 TunaFish2K"
                      maxLength={28}
                      className="w-full rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-2 text-xs text-zinc-100 placeholder:text-zinc-500 focus:border-sky-500 focus:outline-none"
                    />
                    <div className="flex items-center justify-between text-[11px] text-zinc-400">
                      <span>字高 {engrave.sizeMm.toFixed(1)} mm（英文 ≥6mm / 中文 ≥8.5mm）</span>
                      <span className="font-mono text-zinc-500">
                        凹深 {engrave.depthMm.toFixed(2)}mm
                      </span>
                    </div>
                    <input
                      type="range"
                      min={5.0}
                      max={12.0}
                      step={0.5}
                      value={engrave.sizeMm}
                      onChange={(e) => onEngraveChange({ sizeMm: parseFloat(e.target.value) })}
                      className="studio-slider w-full"
                    />
                  </div>

                  {/* AMS 2-color flush infill toggle */}
                  <div className="flex items-center justify-between rounded-lg border border-zinc-800 bg-zinc-950/80 px-2.5 py-1.5 text-xs">
                    <label className="flex items-center gap-2 text-zinc-300 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={colors.engraveUseAms}
                        onChange={(e) => onColorsChange({ engraveUseAms: e.target.checked })}
                        className="rounded accent-sky-500"
                      />
                      <span>模拟 AMS 撞色填字</span>
                    </label>
                    <input
                      type="color"
                      value={colors.engraveInfill}
                      onChange={(e) => onColorsChange({ engraveInfill: e.target.value })}
                      disabled={!colors.engraveUseAms}
                      className="h-5 w-6 cursor-pointer rounded border-0 bg-transparent p-0 disabled:opacity-30"
                    />
                  </div>

                  {/* Custom TTF upload */}
                  <div className="flex items-center justify-between gap-2 text-[11px]">
                    <span className="truncate text-zinc-400">
                      字体：{engrave.customFontName ? engrave.customFontName : '内置粗体 / 思源黑体(按需)'}
                    </span>
                    <button
                      onClick={() => fileRef.current?.click()}
                      className="flex shrink-0 items-center gap-1 rounded border border-zinc-700 bg-zinc-900 px-2 py-1 text-zinc-300 hover:bg-zinc-800"
                    >
                      <Upload className="h-3 w-3" />
                      导入 TTF
                    </button>
                    <input
                      ref={fileRef}
                      type="file"
                      accept=".ttf,.otf"
                      className="hidden"
                      onChange={(e) => {
                        const f = e.target.files?.[0];
                        if (f) onUploadFont(f);
                        e.target.value = '';
                      }}
                    />
                  </div>

                  {/* Build / Clear / Download buttons */}
                  <div className="flex gap-2">
                    <button
                      disabled={engraveBusy || !engrave.text.trim()}
                      onClick={onBuildEngrave}
                      className="flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-zinc-100 py-2 text-xs font-semibold text-zinc-950 hover:bg-white disabled:opacity-40 transition-colors"
                    >
                      {engraveBusy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
                      {engraveBusy ? '布尔计算中...' : '实时 3D 雕刻'}
                    </button>
                    {engraveResult && (
                      <button
                        onClick={onClearEngrave}
                        title="恢复无字纯平上盖"
                        className="rounded-lg border border-zinc-700 bg-zinc-900 px-2.5 text-zinc-400 hover:text-zinc-100"
                      >
                        <RotateCcw className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>

                  {engraveStatus && (
                    <div className="flex items-center gap-1.5 text-[11px] text-sky-300">
                      <Loader2 className="h-3 w-3 animate-spin shrink-0" />
                      <span>{engraveStatus}</span>
                    </div>
                  )}

                  {engraveError && (
                    <div className="flex items-start gap-1.5 rounded-lg border border-red-500/30 bg-red-500/10 p-2 text-[11px] text-red-300">
                      <AlertCircle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                      <span>{engraveError}</span>
                    </div>
                  )}

                  {engraveResult && !engraveBusy && (
                    <div className="space-y-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-2.5">
                      <div className="flex items-center justify-between text-[11px] text-emerald-300">
                        <span className="flex items-center gap-1 font-medium">
                          <CheckCircle2 className="h-3.5 w-3.5" /> 水密网格已就绪
                        </span>
                        <span className="font-mono text-emerald-200/80">
                          {engraveResult.widthMm.toFixed(1)}×{engraveResult.heightMm.toFixed(1)}mm · {engraveResult.triCount} tris
                        </span>
                      </div>
                      <button
                        onClick={onDownloadEngravedStl}
                        className="flex w-full items-center justify-center gap-1.5 rounded-lg bg-emerald-500 py-1.5 text-xs font-semibold text-zinc-950 hover:bg-emerald-400 transition-colors"
                      >
                        <Download className="h-3.5 w-3.5" />
                        下载已雕刻 {edition === 'minislope' ? 'palm_slope_lid.stl' : 'top_cover_palmrest.stl'}
                      </button>
                    </div>
                  )}
                </>
              )}
            </section>

            {/* Standard Printable STLs */}
            <section className="space-y-2">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-zinc-400">标准 0 支撑 STL 直接下载</h2>
              <div className="grid grid-cols-1 gap-1.5 text-xs">
                {[
                  ['底壳 (0° 一体掌托版)', './stl/case_bottom_palmrest.stl'],
                  ['一体上盖 (0° 掌托素颜版)', './stl/top_cover_palmrest.stl'],
                  ['底壳 (16.5° 小掌托版)', './stl/case_bottom_mini_slope.stl'],
                  ['主上盖 (16.5° 小掌托直通版)', './stl/top_cover_mini_slope.stl'],
                  ['16.5° PEI 掌缘盖 (素颜版)', './stl/palm_slope_lid.stl'],
                  ['6 支柱 1.6mm 定位板 (全版通用)', './stl/plate_1.6mm_pla.stl'],
                  ['底壳 (紧凑无掌托版)', './stl/case_bottom_0deg_fdm_flat.stl'],
                  ['上盖 (紧凑无掌托版)', './stl/top_cover_pla.stl'],
                ].map(([label, href]) => (
                  <a
                    key={href}
                    href={href}
                    download
                    className="flex items-center justify-between rounded-lg border border-zinc-800/80 bg-zinc-900/50 px-3 py-1.5 text-zinc-300 hover:border-zinc-700 hover:text-zinc-100"
                  >
                    <span>{label}</span>
                    <Download className="h-3.5 w-3.5 text-zinc-500" />
                  </a>
                ))}
              </div>
            </section>
          </>
        )}

        {/* ==================== MODE 2: ASSEMBLY GUIDED RAILS ==================== */}
        {mode === 'assembly' && (
          <section className="space-y-3">
            <div className="rounded-xl border border-zinc-800 bg-zinc-900/60 p-3 text-xs text-zinc-300 leading-relaxed">
              <p className="font-medium text-zinc-100 mb-1 flex items-center gap-1.5">
                <SlidersHorizontal className="h-3.5 w-3.5 text-sky-400" />
                3D 约束轨道自由拖拽
              </p>
              <p className="text-zinc-400">
                可以直接用鼠标/手指在左侧 3D 视图中<strong className="text-zinc-200">抓住任意零件沿虚线轨道上下滑动</strong>，也可以拖动下方各轨道微调或底部总进度条。
              </p>
            </div>

            <div className="space-y-2">
              {ASSEMBLY_RAILS.filter((r) => {
                if (r.id === 'palm_lid') return edition === 'minislope';
                if (r.id === 'coins') return edition === 'palmrest' || edition === 'minislope';
                return true;
              }).map((rail) => {
                const v = assemblyRails[rail.id];
                const isActive = activeRail === rail.id;
                return (
                  <div
                    key={rail.id}
                    className={`rounded-xl border p-2.5 transition-colors ${
                      isActive
                        ? 'border-sky-500/60 bg-sky-500/10'
                        : 'border-zinc-800/80 bg-zinc-900/50'
                    }`}
                  >
                    <div className="flex items-center justify-between text-xs mb-1.5">
                      <span className="flex items-center gap-1.5 font-medium text-zinc-200">
                        <span className="h-2 w-2 rounded-full" style={{ backgroundColor: rail.accent }} />
                        {rail.label}
                      </span>
                      <span className="font-mono text-[11px] text-zinc-500">
                        {v < 0.03 ? '已归位' : `${Math.round(v * 100)}%`}
                      </span>
                    </div>
                    <input
                      type="range"
                      min={0}
                      max={1}
                      step={0.01}
                      value={v}
                      onChange={(e) => onAssemblyRailChange(rail.id, parseFloat(e.target.value))}
                      className="studio-slider w-full"
                    />
                    <p className="mt-1.5 text-[11px] leading-relaxed text-zinc-400">{rail.shortTip}</p>
                  </div>
                );
              })}
            </div>
          </section>
        )}

        {/* ==================== MODE 3: SOLDERING TEACHING STAGE ==================== */}
        {mode === 'solder' && (
          <section className="space-y-3">
            <div className="flex items-center justify-between gap-2 rounded-xl border border-zinc-800 bg-zinc-900/70 p-3">
              <div>
                <div className="text-xs font-semibold text-zinc-100">
                  当前朝向：{solderFlipBack ? 'PCB 背面 (B.Cu 轴座面)' : 'PCB 正面 (F.Cu 主控面)'}
                </div>
                <div className="text-[11px] text-zinc-400 mt-0.5">
                  {solderFlipBack ? '查看 6 颗凯华 1511 轴座 + 主控铣槽背面' : '查看 RP2040-Zero 邮票孔 + Esc + 卫星轴'}
                </div>
              </div>
              <button
                onClick={onSolderFlipToggle}
                className="flex shrink-0 items-center gap-1.5 rounded-lg bg-zinc-100 px-3 py-1.5 text-xs font-semibold text-zinc-950 hover:bg-white transition-colors"
              >
                <FlipVertical2 className="h-3.5 w-3.5" />
                翻面
              </button>
            </div>

            <div className="space-y-2.5">
              {SOLDER_RAILS.map((rail) => {
                const v = solderRails[rail.id];
                const isActive = activeRail === rail.id;
                return (
                  <div
                    key={rail.id}
                    className={`rounded-xl border p-3 transition-colors ${
                      isActive ? 'border-sky-500/60 bg-sky-500/10' : 'border-zinc-800/80 bg-zinc-900/50'
                    }`}
                  >
                    <div className="flex items-center justify-between text-xs mb-1.5">
                      <span className="flex items-center gap-1.5 font-medium text-zinc-100">
                        <span className="h-2 w-2 rounded-full" style={{ backgroundColor: rail.accent }} />
                        {rail.label}
                      </span>
                      <span className="font-mono text-[11px] text-zinc-500">
                        {v < 0.03 ? '已贴位' : `${Math.round(v * 100)}%`}
                      </span>
                    </div>
                    <input
                      type="range"
                      min={0}
                      max={1}
                      step={0.01}
                      value={v}
                      onChange={(e) => onSolderRailChange(rail.id, parseFloat(e.target.value))}
                      className="studio-slider w-full"
                    />
                    <p className="mt-2 text-[11px] leading-relaxed text-zinc-400">{rail.shortTip}</p>
                  </div>
                );
              })}
            </div>

            <div className="rounded-xl border border-amber-500/25 bg-amber-500/5 p-3 text-[11px] leading-relaxed text-amber-200/90">
              <strong className="text-amber-300">两用焊接提示：</strong>
              主控 18 颗焊盘均为 <code className="rounded bg-amber-500/15 px-1">Ø1.0mm</code> 邮票孔/通孔两用长圆焊盘——尖嘴笔头或无铅锡可直接用退掉塑座的裸排针穿孔直焊（背面剪平多余针脚）；若换了 <code className="rounded bg-amber-500/15 px-1">900M-T-SK</code> 小刀头也可继续邮票孔平贴拖焊。
            </div>
          </section>
        )}

        {/* ==================== MODE 4: PART INSPECTOR CATALOG ==================== */}
        {mode === 'inspect' && (
          <section className="space-y-4">
            <div>
              <h2 className="mb-2 text-xs font-semibold uppercase tracking-wider text-zinc-400">
                全部零件图鉴（点击 360° 独立检视）
              </h2>
              <div className="grid grid-cols-2 gap-1.5">
                {PART_LIST.map((p) => (
                  <button
                    key={p.id}
                    onClick={() => onInspectPartChange(p.id)}
                    className={`rounded-lg border px-2.5 py-2 text-left text-xs transition-colors ${
                      inspectPart === p.id
                        ? 'border-zinc-200 bg-zinc-100 text-zinc-950 font-semibold'
                        : 'border-zinc-800 bg-zinc-900/60 text-zinc-300 hover:border-zinc-700'
                    }`}
                  >
                    <div className="truncate">{p.name}</div>
                    <div
                      className={`mt-0.5 text-[10px] truncate ${
                        inspectPart === p.id ? 'text-zinc-600' : 'text-zinc-500'
                      }`}
                    >
                      {p.budget}
                    </div>
                  </button>
                ))}
              </div>
            </div>

            {/* Active Part Engineering Spec Card */}
            {(() => {
              const spec = PART_CATALOG[inspectPart];
              return (
                <div className="space-y-3 rounded-xl border border-zinc-800 bg-zinc-900/60 p-3.5">
                  <div>
                    <span className="inline-block rounded bg-zinc-800 px-1.5 py-0.5 text-[10px] text-zinc-400">
                      {spec.category}
                    </span>
                    <h3 className="mt-1.5 text-sm font-semibold text-zinc-100">{spec.name}</h3>
                    <p className="font-mono text-[11px] text-zinc-400 mt-0.5">{spec.subtitle}</p>
                  </div>

                  <div className="grid grid-cols-2 gap-2 rounded-lg border border-zinc-800/80 bg-zinc-950/70 p-2.5 text-[11px]">
                    <div>
                      <div className="text-zinc-500">用量</div>
                      <div className="text-zinc-200 font-medium mt-0.5">{spec.qty}</div>
                    </div>
                    <div>
                      <div className="text-zinc-500">参考预算</div>
                      <div className="text-emerald-400 font-medium mt-0.5">{spec.budget}</div>
                    </div>
                    <div className="col-span-2 pt-1 border-t border-zinc-800/80">
                      <div className="text-zinc-500">规格 / 切片参数</div>
                      <div className="text-zinc-300 mt-0.5">{spec.materialOrSpec}</div>
                    </div>
                    <div className="col-span-2 pt-1 border-t border-zinc-800/80">
                      <div className="text-zinc-500">淘宝 / 1688 采购关键词</div>
                      <div className="font-mono text-sky-300 mt-0.5 select-all">{spec.bomKeyword}</div>
                    </div>
                  </div>

                  <div className="space-y-1.5">
                    <div className="text-[11px] font-semibold text-zinc-300">工程亮点</div>
                    <ul className="space-y-1 text-[11px] leading-relaxed text-zinc-400 list-disc pl-4">
                      {spec.highlights.map((h, i) => (
                        <li key={i}>{h}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="space-y-1.5 rounded-lg border border-zinc-800 bg-zinc-950/60 p-2.5">
                    <div className="text-[11px] font-semibold text-amber-300">实操避坑</div>
                    <ul className="space-y-1 text-[11px] leading-relaxed text-zinc-400 list-disc pl-4">
                      {spec.tips.map((t, i) => (
                        <li key={i}>{t}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              );
            })()}
          </section>
        )}
      </div>
    </aside>
  );
}
