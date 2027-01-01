import { Cpu, Eye, Layers, Palette, Box, Share2, Check } from 'lucide-react';
import type { AppMode, Edition } from '../types';

interface TopBarProps {
  mode: AppMode;
  onModeChange: (m: AppMode) => void;
  edition: Edition;
  onEditionChange: (e: Edition) => void;
  xray: boolean;
  onXrayToggle: () => void;
  copied: boolean;
  onCopyShare: () => void;
}

const MODES: { id: AppMode; label: string; icon: typeof Palette }[] = [
  { id: 'studio', label: '配色与雕刻', icon: Palette },
  { id: 'assembly', label: '轨道拆装', icon: Layers },
  { id: 'solder', label: '焊接教学', icon: Cpu },
  { id: 'inspect', label: '零件图鉴', icon: Box },
];

export function TopBar({
  mode,
  onModeChange,
  edition,
  onEditionChange,
  xray,
  onXrayToggle,
  copied,
  onCopyShare,
}: TopBarProps) {
  return (
    <header className="flex h-12 shrink-0 items-center justify-between gap-2 border-b border-zinc-800/90 bg-zinc-950 px-3 sm:px-4">
      {/* Brand */}
      <div className="flex items-center gap-2 min-w-0">
        <span className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-zinc-100 text-xs font-bold text-zinc-950">
          IF
        </span>
        <div className="hidden sm:flex items-baseline gap-1.5 truncate">
          <span className="text-sm font-semibold tracking-tight text-zinc-100">In Falsus 6K</span>
          <span className="rounded bg-zinc-800 px-1.5 py-0.5 font-mono text-[10px] text-zinc-400">v2</span>
        </div>
      </div>

      {/* Mode Switcher */}
      <nav className="flex items-center gap-0.5 rounded-lg border border-zinc-800 bg-zinc-900/90 p-0.5">
        {MODES.map(({ id, label, icon: Icon }) => {
          const active = mode === id;
          return (
            <button
              key={id}
              onClick={() => onModeChange(id)}
              className={`flex items-center gap-1.5 rounded-md px-2 sm:px-2.5 py-1 text-[11px] sm:text-xs font-medium whitespace-nowrap transition-colors ${
                active
                  ? 'bg-zinc-100 text-zinc-950 shadow-sm'
                  : 'text-zinc-400 hover:text-zinc-100'
              }`}
            >
              <Icon className="hidden sm:block h-3.5 w-3.5" />
              <span>{label}</span>
            </button>
          );
        })}
      </nav>

      {/* Quick Actions */}
      <div className="flex items-center gap-1.5 shrink-0">
        {(mode === 'studio' || mode === 'assembly' || mode === 'inspect') && (
          <div className="hidden md:flex items-center rounded-lg border border-zinc-800 bg-zinc-900 p-0.5 text-[11px]">
            <button
              onClick={() => onEditionChange('palmrest')}
              className={`rounded px-2 py-0.5 transition-colors ${
                edition === 'palmrest' ? 'bg-zinc-700 text-zinc-100 font-medium' : 'text-zinc-400 hover:text-zinc-200'
              }`}
            >
              掌托版
            </button>
            <button
              onClick={() => onEditionChange('minislope')}
              className={`rounded px-2 py-0.5 transition-colors ${
                edition === 'minislope' ? 'bg-zinc-700 text-zinc-100 font-medium' : 'text-zinc-400 hover:text-zinc-200'
              }`}
            >
              16.5° 小掌托
            </button>
            <button
              onClick={() => onEditionChange('compact')}
              className={`rounded px-2 py-0.5 transition-colors ${
                edition === 'compact' ? 'bg-zinc-700 text-zinc-100 font-medium' : 'text-zinc-400 hover:text-zinc-200'
              }`}
            >
              紧凑版
            </button>
          </div>
        )}

        {(mode === 'studio' || mode === 'assembly') && (
          <button
            onClick={onXrayToggle}
            title="半透透视（查看卡扣与轴座底托）"
            className={`flex items-center gap-1 rounded-lg border px-2 py-1 text-xs transition-colors ${
              xray
                ? 'border-sky-500/60 bg-sky-500/15 text-sky-300'
                : 'border-zinc-800 bg-zinc-900 text-zinc-400 hover:text-zinc-200'
            }`}
          >
            <Eye className="h-3.5 w-3.5" />
            <span className="hidden lg:inline">透视</span>
          </button>
        )}

        <button
          onClick={onCopyShare}
          title="复制当前配色配置链接"
          className="flex items-center gap-1 rounded-lg border border-zinc-800 bg-zinc-900 px-2 py-1 text-xs text-zinc-300 hover:bg-zinc-800 transition-colors"
        >
          {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Share2 className="h-3.5 w-3.5" />}
          <span className="hidden lg:inline">{copied ? '已复制' : '分享配色'}</span>
        </button>
      </div>
    </header>
  );
}
