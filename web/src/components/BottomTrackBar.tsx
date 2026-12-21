import { Minimize2, Maximize2 } from 'lucide-react';
import type { AppMode } from '../types';
import { ASSEMBLY_RAILS, SOLDER_RAILS } from '../data/parts';

interface BottomTrackBarProps {
  mode: AppMode;
  masterProgress: number;
  onMasterChange: (val: number) => void;
  activeRail: string | null;
}

export function BottomTrackBar({
  mode,
  masterProgress,
  onMasterChange,
  activeRail,
}: BottomTrackBarProps) {
  if (mode !== 'assembly' && mode !== 'solder') return null;

  const list = mode === 'assembly' ? ASSEMBLY_RAILS : SOLDER_RAILS;
  const activeMeta = list.find((r) => r.id === activeRail);

  return (
    <div className="shrink-0 border-t border-zinc-800/90 bg-zinc-950/95 px-4 py-2.5">
      <div className="flex flex-col gap-1.5">
        <div className="flex items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2 min-w-0">
            <span className="shrink-0 font-medium text-zinc-200">
              {mode === 'assembly' ? '总装轨道滑块' : '焊接拆解滑块'}
            </span>
            <span className="truncate text-[11px] text-zinc-400">
              {activeMeta
                ? `${activeMeta.label} — ${activeMeta.shortTip}`
                : '拖拉下方总轨道，或在 3D 场景中直接抓住单个零件沿虚线拖曳'}
            </span>
          </div>
          <div className="flex shrink-0 items-center gap-1.5">
            <button
              onClick={() => onMasterChange(0)}
              className="flex items-center gap-1 rounded-md border border-zinc-800 bg-zinc-900 px-2 py-1 text-[11px] text-zinc-300 hover:bg-zinc-800"
            >
              <Minimize2 className="h-3 w-3" />
              合体
            </button>
            <button
              onClick={() => onMasterChange(1)}
              className="flex items-center gap-1 rounded-md border border-zinc-800 bg-zinc-900 px-2 py-1 text-[11px] text-zinc-300 hover:bg-zinc-800"
            >
              <Maximize2 className="h-3 w-3" />
              全展开
            </button>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <span className="font-mono text-[10px] text-zinc-500 w-9">0%</span>
          <input
            type="range"
            min={0}
            max={1}
            step={0.005}
            value={masterProgress}
            onChange={(e) => onMasterChange(parseFloat(e.target.value))}
            className="studio-slider flex-1"
          />
          <span className="font-mono text-[10px] text-zinc-400 w-9 text-right">
            {Math.round(masterProgress * 100)}%
          </span>
        </div>
      </div>
    </div>
  );
}
