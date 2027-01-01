import type { AssemblyRailId, ColorConfig, PartId, PartSpec, SolderRailId } from '../types';

export const U = 19.05;

export interface KeyDef {
  name: string;
  cx: number;
  cy: number;
  uWidth: number;
  hasStab: boolean;
  homing?: boolean;
  role: 'alpha' | 'mod' | 'space';
  model: string;
}

export const KEYS: KeyDef[] = [
  { name: 'LShift', cx: 1.125 * U, cy: -1.0 * U, uWidth: 2.25, hasStab: true, role: 'mod', model: './models/keycap_225u.glb' },
  { name: 'A', cx: 2.250 * U, cy: 0.0, uWidth: 1.0, hasStab: false, role: 'alpha', model: './models/keycap_1u.glb' },
  { name: 'S', cx: 3.250 * U, cy: 0.0, uWidth: 1.0, hasStab: false, role: 'alpha', model: './models/keycap_1u.glb' },
  { name: 'D', cx: 4.250 * U, cy: 0.0, uWidth: 1.0, hasStab: false, role: 'alpha', model: './models/keycap_1u.glb' },
  { name: 'F', cx: 5.250 * U, cy: 0.0, uWidth: 1.0, hasStab: false, homing: true, role: 'alpha', model: './models/keycap_1u_homing.glb' },
  { name: 'Space', cx: 5.625 * U, cy: -2.0 * U, uWidth: 2.75, hasStab: true, role: 'space', model: './models/keycap_275u_convex.glb' },
];

export const ESC_POS: [number, number] = [4.50, 6.00];
export const RP_POS: [number, number] = [22.50, 2.45];
export const BOOT_POS: [number, number] = [18.00, -1.80];
export const RESET_POS: [number, number] = [27.00, -1.80];
export const Z_PCB_BOT = 7.50;
export const Z_PCB_TOP = 9.10;

export const MOUNT_HOLES: [number, number][] = [
  [4.50, -5.00],
  [4.50, -45.50],
  [68.00, -47.00],
  [130.00, -19.05],
  [130.00, 8.00],
];

export const FEET_COMPACT: [number, number][] = [
  [6.00, 9.00], [66.75, 9.00], [116.00, 9.00],
  [19.00, -46.50], [85.00, -46.50], [127.00, -46.50],
];

export const FEET_PALM: [number, number][] = [
  [6.00, 9.00], [66.75, 9.00], [116.00, 9.00],
  [6.00, -103.00], [66.75, -103.00], [127.00, -103.00],
];

export const FEET_MINISLOPE: [number, number][] = [
  [6.00, 9.00], [66.75, 9.00], [116.00, 9.00],
  [16.00, -83.00], [66.75, -83.00], [117.50, -83.00],
];

// 6 stacks x 3 Chinese 1-jiao stainless coins inside mini-slope optional front vault (Y = -72)
export const MINI_COIN_STACKS: [number, number][] = Array.from({ length: 6 }, (_, c) => [11.75 + c * 22.0, -72.0]);

// 12 stacks x 7 Chinese 1-jiao stainless coins inside palm vault (Y = -111 .. -61, X = -2 .. 135)
export const COIN_STACKS: [number, number][] = (() => {
  const res: [number, number][] = [];
  for (let r = 0; r < 2; r++) {
    const cy = -73.0 - r * 22.0;
    for (let c = 0; c < 6; c++) {
      const cx = 11.75 + c * 22.0;
      res.push([cx, cy]);
    }
  }
  return res;
})();

export interface RailMeta<T extends string> {
  id: T;
  label: string;
  shortTip: string;
  /** Rail travel vector in CAD mm (x, y, z) when rail progress = 1.0 */
  travel: [number, number, number];
  /** Anchor point in CAD mm for drawing the dashed 3D guide rail */
  guideAnchor: [number, number, number];
  /** Window [start, end] inside the master 0..1 scrubber */
  masterWindow: [number, number];
  accent: string;
}

export const ASSEMBLY_RAILS: RailMeta<AssemblyRailId>[] = [
  {
    id: 'keycaps',
    label: '键帽 (6 颗)',
    shortTip: '垂直套入 MX 十字轴心与 2u 卫星轴假轴，F 键带盲点定位',
    travel: [0, 0, 74],
    guideAnchor: [61.91, 0, 26],
    masterWindow: [0.0, 0.24],
    accent: '#38bdf8',
  },
  {
    id: 'top_cover',
    label: '主上盖外壳',
    shortTip: '垂直压下，四周低应变隐藏卡扣咔嗒锁紧，Esc 内套筒自动遮蔽绿板（小掌托版两盖可任意顺序零刮擦独立拆卸）',
    travel: [0, 0, 56],
    guideAnchor: [66.75, -20, 17.5],
    masterWindow: [0.14, 0.42],
    accent: '#818cf8',
  },
  {
    id: 'palm_lid',
    label: '16.5° PEI 翻扣掌缘盖',
    shortTip: '沿 16.5° 法向咔嗒扣入前斜仓（平贴纹理 PEI 打印零层纹），前底暗槽免工具 1 秒无损抠开',
    travel: [0, -14.2, 47.9],
    guideAnchor: [66.75, -76.0, 11.5],
    masterWindow: [0.10, 0.36],
    accent: '#34d399',
  },
  {
    id: 'switches',
    label: 'MX 机械轴 (6 颗)',
    shortTip: '穿过定位板垂直按入凯华 1511 轴座；底壳自带 0.40mm 冗余支撑砧防顶脱',
    travel: [0, 0, 42],
    guideAnchor: [80.96, 0, 15],
    masterWindow: [0.30, 0.56],
    accent: '#fb7185',
  },
  {
    id: 'plate',
    label: '6 支柱 1.6mm 定位板',
    shortTip: '6 根 3.35mm 调平支柱直接落在 PCB 空白处，消除装轴翘板与中段塌陷',
    travel: [0, 0, 28],
    guideAnchor: [42.86, -12, 13.5],
    masterWindow: [0.46, 0.68],
    accent: '#e2e8f0',
  },
  {
    id: 'screws',
    label: 'M2×6 自攻螺丝 (5 颗)',
    shortTip: '先逆时针倒转半圈找螺纹再顺时针拧紧，手拧贴紧不晃即停',
    travel: [0, 0, 22],
    guideAnchor: [68.0, -47.0, 9.5],
    masterWindow: [0.58, 0.78],
    accent: '#fbbf24',
  },
  {
    id: 'pcb_unit',
    label: '主板总成 (PCB + 电子件)',
    shortTip: 'USB-C 端对准后方 14mm 宽槽垂直落入底壳 5 根 M2 螺柱',
    travel: [0, 0, 14],
    guideAnchor: [22.5, 2.45, 8.5],
    masterWindow: [0.68, 0.88],
    accent: '#34d399',
  },
  {
    id: 'coins',
    label: '1 角硬币配重',
    shortTip: '大掌托仓可平铺 12 摞×7 枚（~269g）；16.5° 小掌托迷你仓可选放 6 摞×3 枚（~58g）或 4mm 车用配重块',
    travel: [0, 0, 26],
    guideAnchor: [66.75, -74.0, 6.0],
    masterWindow: [0.64, 0.90],
    accent: '#cbd5e1',
  },
  {
    id: 'feet',
    label: 'Ø15×2mm 硅胶圆脚垫',
    shortTip: '直接撕背胶按入底面 6 颗 Ø15.6×1.0mm 沉槽，零露胶不粘灰',
    travel: [0, 0, -18],
    guideAnchor: [66.75, 9.0, 0.0],
    masterWindow: [0.76, 1.0],
    accent: '#94a3b8',
  },
];

export const SOLDER_RAILS: RailMeta<SolderRailId>[] = [
  {
    id: 'rp2040',
    label: '正面 · RP2040-Zero 主控',
    shortTip: '顶边贯通 10.6×22.0mm U 型开窗让 USB 侧及背面突起器件 0mm 贴平沉入；18 颗 Ø1.0mm 两用通孔长圆焊盘同时支持退塑排针/裸针通孔焊与邮票孔拖焊',
    travel: [0, 0, 22],
    guideAnchor: [22.50, 2.45, 2.5],
    masterWindow: [0.0, 0.36],
    accent: '#38bdf8',
  },
  {
    id: 'esc_switch',
    label: '正面 · 12×12×6mm Esc 微动',
    shortTip: '4 脚直插插入左上角 4 个 Ø1.3mm 金属化通孔，对角通断任意方向均正确，背面焊好后剪平引脚',
    travel: [0, 0, 18],
    guideAnchor: [4.50, 6.00, 2.5],
    masterWindow: [0.18, 0.50],
    accent: '#fb923c',
  },
  {
    id: 'kailh_sockets',
    label: '背面 · 凯华 1511 热插拔轴座 (6 颗)',
    shortTip: '翻至 PCB 背面！两根定位柱按入 Ø3.05mm 圆孔贴平，金属焊片落在加宽 +0.40mm 的金色焊盘上（已做 GND 十字热隔离，无铅锡也好焊）',
    travel: [0, 0, -20],
    guideAnchor: [61.91, 2.54, -1.5],
    masterWindow: [0.42, 0.78],
    accent: '#facc15',
  },
  {
    id: 'stabilizers',
    label: '正面装/背面锁 · 2u PCB 卫星轴 (2 组)',
    shortTip: '先装好钢丝（假轴双孔面朝大开口，钢丝进最下孔）；带钢丝端斜勾进下方 Ø3.99mm 大孔，上方按进 Ø3.05mm 小孔（卡扣咔嗒锁死 / 螺丝款背面加垫片用 PH0 拧紧）',
    travel: [0, 0, 24],
    guideAnchor: [21.43, -19.05, 3.0],
    masterWindow: [0.64, 1.0],
    accent: '#a78bfa',
  },
];

export const DEFAULT_COLORS: ColorConfig = {
  topCover: '#2d323b',
  bottomCase: '#1f232a',
  plate: '#e2e8f0',
  pcbMask: '#166534',
  switchStem: '#ef4444',
  keycapAlpha: '#e8ecf2',
  keycapMod: '#364152',
  keycapSpace: '#2563eb',
  engraveInfill: '#38bdf8',
  engraveUseAms: false,
  finish: 'matte',
  keycapMaterial: 'pbt',
};

export interface ColorPreset {
  name: string;
  swatch: [string, string, string];
  colors: Partial<ColorConfig>;
}

export const COLOR_PRESETS: ColorPreset[] = [
  {
    name: '冷峻工业灰',
    swatch: ['#2d323b', '#e8ecf2', '#2563eb'],
    colors: {
      topCover: '#2d323b', bottomCase: '#1f232a', plate: '#e2e8f0',
      pcbMask: '#166534', keycapAlpha: '#e8ecf2', keycapMod: '#364152', keycapSpace: '#2563eb',
      engraveInfill: '#38bdf8', finish: 'matte', keycapMaterial: 'pbt',
    },
  },
  {
    name: '黑透水晶 PC',
    swatch: ['#181a1f', '#64748b', '#38bdf8'],
    colors: {
      topCover: '#1b1e24', bottomCase: '#121418', plate: '#cbd5e1',
      pcbMask: '#181a1f', switchStem: '#ef4444', keycapAlpha: '#94a3b8', keycapMod: '#334155', keycapSpace: '#38bdf8',
      engraveInfill: '#38bdf8', finish: 'cf', keycapMaterial: 'clear',
    },
  },
  {
    name: '极简奶白复古',
    swatch: ['#f1ede4', '#d6cfc2', '#e05a3a'],
    colors: {
      topCover: '#f1ede4', bottomCase: '#d6cfc2', plate: '#27272a',
      pcbMask: '#18181b', keycapAlpha: '#faf8f5', keycapMod: '#c4bdb0', keycapSpace: '#e05a3a',
      engraveInfill: '#e05a3a', finish: 'matte', keycapMaterial: 'pbt',
    },
  },
  {
    name: '碳纤全黑武士',
    swatch: ['#181a1f', '#272b33', '#f59e0b'],
    colors: {
      topCover: '#181a1f', bottomCase: '#111317', plate: '#f59e0b',
      pcbMask: '#18181b', keycapAlpha: '#262930', keycapMod: '#1a1d22', keycapSpace: '#f59e0b',
      engraveInfill: '#f59e0b', finish: 'cf', keycapMaterial: 'pbt',
    },
  },
  {
    name: '雾透冰川蓝',
    swatch: ['#1e3a5f', '#e0f2fe', '#38bdf8'],
    colors: {
      topCover: '#1e3a5f', bottomCase: '#13243b', plate: '#e2e8f0',
      pcbMask: '#1e3a8a', keycapAlpha: '#e0f2fe', keycapMod: '#7dd3fc', keycapSpace: '#0284c7',
      engraveInfill: '#7dd3fc', finish: 'satin', keycapMaterial: 'frosted',
    },
  },
  {
    name: '初号机紫绿',
    swatch: ['#4c2882', '#2a1a47', '#84cc16'],
    colors: {
      topCover: '#4c2882', bottomCase: '#24143d', plate: '#84cc16',
      pcbMask: '#581c87', keycapAlpha: '#3b2063', keycapMod: '#1f1630', keycapSpace: '#84cc16',
      engraveInfill: '#84cc16', finish: 'matte', keycapMaterial: 'pbt',
    },
  },
];

export const PCB_SWATCHES = [
  { name: '经典绿', hex: '#166534' },
  { name: '哑黑色', hex: '#181a1f' },
  { name: '象牙白', hex: '#e7e5e4' },
  { name: '宝蓝色', hex: '#1d4ed8' },
  { name: '嘉立创紫', hex: '#581c87' },
  { name: '中国红', hex: '#991b1b' },
];

export const SWITCH_SWATCHES = [
  { name: '红轴 (线性)', hex: '#ef4444' },
  { name: '快银轴', hex: '#cbd5e1' },
  { name: 'G 黄 Pro', hex: '#eab308' },
  { name: '茶轴 (段落)', hex: '#92400e' },
  { name: '青轴', hex: '#0284c7' },
];

export const PART_CATALOG: Record<PartId, PartSpec> = {
  top_cover: {
    id: 'top_cover',
    name: '主上盖（一体/小掌托/紧凑）',
    subtitle: 'top_cover_palmrest / top_cover_mini_slope / top_cover_pla',
    category: '3D 打印结构件',
    qty: '1 件',
    budget: '掌托 ~57g / 小掌托 ~28g / 紧凑 ~28g',
    materialOrSpec: 'PETG / PLA+ · 0.2mm 层高 · 4 层墙 · 大面朝下贴 PEI 0 支撑',
    bomKeyword: '3D 打印自产 / 嘉立创 MJF 黑色尼龙',
    highlights: [
      '全部 3 套版本主顶面均 100% 平贴纹理 PEI 热床打印，获得零层纹一致磨砂质感',
      '16.5° 小掌托版专属直通前角（R0.3）+ 3 阶 1.98mm 饱满凸弧前唇，与 palm_slope_lid 构成对称圆润 CNC 影线槽且任意拆装 0 刮擦',
      '内置 Esc 遮光套筒（ID Ø10.4 / OD Ø13.6mm，45° 内倒角 0 支撑）全角度遮住绿板',
      '精准对齐微雪官方 STEP 的对称 BOOT / RESET 双 Ø3.4mm 针孔 + 0.4mm 凹刻 B / R',
      '1.22mm 低应变悬臂卡扣（应变 < PLA 屈服极限），反复拆装不发松',
    ],
    tips: [
      '模型已预倒扣翻转，切片软件导入后直接平贴纹理 PEI 热床、关闭支撑即可打印',
      '打印完成后请等热床自然冷却至 40℃ 以下再取件，防止大平面上盖翘边',
    ],
    modelUrl: './models/top_cover_palmrest.glb',
    inspectScale: 1.0,
  },
  palm_lid: {
    id: 'palm_lid',
    name: '16.5° PEI 翻扣掌缘盖',
    subtitle: 'palm_slope_lid.stl (148.5 × 37.6 mm · 16.5° 缓坡)',
    category: '3D 打印结构件',
    qty: '1 件（16.5° 小掌托版专用）',
    budget: 'PETG ~19.5g',
    materialOrSpec: 'PETG / PLA+ · 0.2mm 层高 · 4 层墙 · 掌托大面平贴 PEI 0 支撑',
    bomKeyword: '3D 打印自产（与主上盖同盘 256×256 PEI 一次直出）',
    highlights: [
      '16.5° 人体工学缓坡大面 100% 正朝下平贴纹理 PEI 打印，零层纹且 tan(16.5°)=0.296 < 皮肤摩擦系数绝不溜手',
      '专为“手掌下 1/4 搁键盘边缘”握姿定制：35.3mm 宽幅平贴承托，前端 2 阶柔和圆唇收至 5.8mm 低唇口不顶腕管',
      '后沿 3 阶镜像凸圆弧 + 45° 自居中定位舌 + 左右低应变双斜面卡扣，前端暗槽免金属工具 1 秒无损抠开且 0 刮擦主上盖',
      '支持浏览器 WASM 实时在平贴热床的 PEI 大面右下角 0° 悬垂高清雕刻中英文并导出水密 STL',
    ],
    tips: [
      'STL 默认为 100% 素颜无字且已预排平贴 PEI 面朝下，导入切片软件关闭支撑即可打印',
      '建议与 top_cover_mini_slope.stl 同盘同方向摆放，让两张 PEI 纹理颗粒与色泽 100% 一致',
    ],
    modelUrl: './models/palm_slope_lid.glb',
    inspectScale: 1.15,
  },
  bottom_case: {
    id: 'bottom_case',
    name: '配重防滑底壳',
    subtitle: 'case_bottom_palmrest / case_bottom_mini_slope / case_bottom_0deg',
    category: '3D 打印结构件',
    qty: '1 件',
    budget: '掌托 ~92g / 小掌托 ~81g / 紧凑 ~58g',
    materialOrSpec: 'PETG / PLA+ · 0.2mm 层高 · 4 层墙 · 30% Gyroid · 0 支撑',
    bomKeyword: '3D 打印自产 / 嘉立创 MJF 黑色尼龙',
    highlights: [
      '内置 6 组凯华 1511 热插拔轴座防顶脱支撑砧（Z=5.30mm，留 0.40mm 安全冗余），插轴绝不顶掉焊盘',
      '底面内置 6 颗 Ø15.6×1.0mm 圆脚垫沉槽，贴现成 Ø15×2mm 3M 硅胶垫零露胶不粘灰',
      '大掌托版带 140.7×53.2×12.9mm 均匀大平仓（84~98 枚硬币）；16.5° 小掌托版带直通侧墙连贯 CNC 腰线 + 前脚垫直撑坡底（Y=-83，4.26kgf 抗倾覆）+ 迷你配重仓',
      '5 根加强筋 M2×6 自攻螺柱（Ø1.65mm 预孔 + 45° 导向口）',
    ],
    tips: [
      '装 PCB 前先拿 1 颗 M2×6 螺丝空拧预攻 3~4mm 螺纹，后续拆装 20 次不滑丝',
      '封箱打印机打 PETG 时建议推开顶盖一小条缝散热，内藏卡扣槽更干脆',
    ],
    modelUrl: './models/case_bottom_palmrest.glb',
    inspectScale: 1.0,
  },
  plate: {
    id: 'plate',
    name: '6 支柱力学防翘定位板',
    subtitle: 'plate_1.6mm_pla.stl',
    category: '3D 打印结构件',
    qty: '1 件',
    budget: 'PETG ~13.6g',
    materialOrSpec: '1.6mm 主板面 + 6× 3.35mm 调平支柱 · 顶/底各 5 层实心 · 0 支撑',
    bomKeyword: '3D 打印自产（紧凑版 & 掌托版 100% 通用）',
    highlights: [
      '6 根调平支柱经力学凸包演算布局，6 颗轴全部落在支撑凸包内部，按压装轴不翘不塌',
      '14.15×14.15mm 轴孔已预留 FDM 收缩补偿，轴体咔嗒紧配不晃',
      '2u PCB 卫星轴避让孔同时兼容卡扣式与螺丝式两种 1.6mm PCB 卫星轴',
    ],
    tips: [
      'STL 已预先倒扣（6 根支柱朝上），直接 0 支撑平贴热床打印',
      '装机时无需拧螺丝，直接垂直放上再靠 6 颗轴体定位锁紧',
    ],
    modelUrl: './models/plate.glb',
    inspectScale: 1.1,
  },
  pcb: {
    id: 'pcb',
    name: 'In Falsus 6K+Esc v2 主板',
    subtitle: '139.5 × 66.0 × 1.6 mm · 2 层 FR-4',
    category: 'PCB 与电子元件',
    qty: '1 片（5 片起打）',
    budget: '均摊 ¥7~8 / 片',
    materialOrSpec: '嘉立创双层板 · 1.6mm FR-4 · 有铅/无铅喷锡 · 阻焊色任选',
    bomKeyword: '嘉立创打样（直接上传 Gerber_infalsus_6k_v2.zip）',
    highlights: [
      '主控正下方顶边贯通 10.6×22.0mm U 型开口铣槽（并入连续 Edge.Cuts）：USB-C 端固定脚与背面全部突起器件 100% 悬空沉入，实现 0mm 纯平贴合',
      '18 颗 Ø1.0mm 邮票孔/通孔两用加长焊盘（3.60×1.65mm 长圆双面覆铜）：设备一般可穿排针/裸针通孔直焊，有刀头也可继续邮票孔拖焊',
      '凯华轴座焊盘加宽 +0.40mm 且底层 GND 铺铜带十字热隔离，无铅锡也能迅速化锡',
      '7 键直连 GPIO（GP0~GP6），无矩阵、无二极管、真全键无冲 1000Hz',
    ],
    tips: [
      '下单时“半孔 / 方形槽孔金属化”务必选【不需要】，否则会被加收上百元工艺费',
      '实机已通过嘉立创 EDA 专业版 DRC 0 报错与 2D 透空制造预览核验',
    ],
    modelUrl: './models/pcb_v2.glb',
    inspectScale: 1.05,
  },
  rp2040: {
    id: 'rp2040',
    name: 'RP2040-Zero 主控开发板',
    subtitle: '微雪官方 STEP 真实 1:1 模型 (18.0 × 23.5 mm)',
    category: 'PCB 与电子元件',
    qty: '1 块',
    budget: '国产兼容 ¥7~9 / 微雪原版 ¥15',
    materialOrSpec: 'RP2040 双核 ARM · USB-C · 不焊排针版 · 邮票孔平贴',
    bomKeyword: 'RP2040-Zero 开发板 不焊排针',
    highlights: [
      '支持 QMK + Vial 1000Hz 回报率与 asym_eager_defer_pk 按下 0ms 消抖',
      '背面 QFN56 主控、Flash 与晶振直接沉入 v2 主板铣槽，不再垫高悬空',
      '板载对称 BOOT（左）/ RESET（右）双实体微动，与上盖 B / R 双针孔 0.01mm 对齐',
    ],
    tips: [
      '购买时认准【不焊排针】版本，直接平贴在主板正面拖焊邮票孔',
      '推荐给烙铁换一颗几块钱的 900M-T-SK 小刀头，350℃ 拖焊 1 分钟搞定',
    ],
    modelUrl: './models/rp2040_zero.glb',
    inspectScale: 4.0,
  },
  kailh_1511: {
    id: 'kailh_1511',
    name: '凯华 1511 热插拔轴座',
    subtitle: 'Kailh PG151101S11 (标准 MX 高轴)',
    category: 'PCB 与电子元件',
    qty: '6 颗（建议买 10 颗装）',
    budget: '¥4~6',
    materialOrSpec: '标准 MX 轴座 · 额定插拔 100 次 · 背面贴片焊接',
    bomKeyword: '凯华 1511 MX 热插拔轴座 PG151101S11',
    highlights: [
      '两根 Ø3.0mm 定位柱插入 PCB 背面定位孔防呆，不会焊歪',
      '配合 v2 底壳正下方的实心支撑砧，换轴大力按压也不怕顶掉焊盘',
    ],
    tips: [
      '一定认准【1511 高轴】，千万不要买成 1350 矮轴座！',
      '焊接在 PCB 背面（对照白色方框丝印），焊盘一侧先挂点锡固定再焊另一侧',
    ],
    modelUrl: './models/kailh_1511.glb',
    inspectScale: 5.5,
  },
  stab_2u: {
    id: 'stab_2u',
    name: '1.6mm 2u PCB 卫星轴',
    subtitle: '卡扣式 / 螺丝式 100% 通用 (LShift & Space)',
    category: '机械大键与轴帽',
    qty: '2 组 (2u)',
    budget: '¥10~18（散装/佳达隆/Neo 2u）',
    materialOrSpec: '1.6mm 标准 PCB 厚度 · 2u 钢丝跨距 23.88mm',
    bomKeyword: '佳达隆 PCB卫星轴 2u 单颗 / 无钢卫星轴 2u 1.6mm',
    highlights: [
      '2.25u LShift 与 2.75u 短空格均使用标准 2u PCB 卫星轴',
      'PCB 孔位同时兼容免螺丝卡扣式（Cherry / Neo 卫）与螺丝式（佳达隆 / Owlab V3）',
    ],
    tips: [
      '千万不要买成【钢板卫星轴】！且厚度务必确认选【1.6mm】',
      '装假轴防反口诀：侧面【有 2 个洞的那一面】朝向外壳大开口，钢丝插入最下面那个孔！',
      '在盖定位板之前装好卫星轴；钢丝两端弯折处薄涂润滑脂即可彻底消钢丝音',
    ],
    modelUrl: './models/stab_2u.glb',
    inspectScale: 3.4,
  },
  esc_switch: {
    id: 'esc_switch',
    name: '12×12×6mm Esc 暂停微动',
    subtitle: '直插 4 脚轻触开关 (6H 高度)',
    category: 'PCB 与电子元件',
    qty: '1 颗（买 5 颗备件）',
    budget: '¥2~3',
    materialOrSpec: '12×12×6mm · 自带 Ø6.8mm 宽圆键面 · 下凹 2.4mm 防误触',
    bomKeyword: '12×12×6mm 直插 4 脚轻触开关 6H',
    highlights: [
      '放在左上角远端且下凹 2.4mm，打音游狂拍绝不误触暂停',
      'v2 上盖一体化遮光套筒全角度遮住绿板，兼容市面上全部 12×12×6mm 规格微动',
      '刷好固件后按住 Esc 插 USB 线可直接通过 Bootmagic 进入刷机盘',
    ],
    tips: [
      '选总高【6mm】（6H），自带圆帽无需另购按键帽',
      '对角脚通断，任意旋转方向插焊都完全正确，焊完背面把多余引脚剪平即可',
    ],
    modelUrl: './models/esc_switch.glb',
    inspectScale: 5.5,
  },
  mx_switch: {
    id: 'mx_switch',
    name: '标准 MX 机械轴体',
    subtitle: '3 脚 / 5 脚 MX 高轴全兼容',
    category: '机械大键与轴帽',
    qty: '6 颗',
    budget: '自备 / 另购 ¥12~25',
    materialOrSpec: '标准十字轴心 · 支持 3 脚 & 5 脚定位柱 · 热插拔免焊',
    bomKeyword: 'Cherry MX2A 红轴 / 佳达隆 G 红 Pro 3.0 / TTC 烈焰红 V2',
    highlights: [
      '5 脚孔位完整保留，无钢/软定位板下插 5 脚轴更加纹丝不动',
      '推荐触发干爽、回弹跟手的线性轴打《In Falsus》高 BPM 地板轨道',
    ],
    tips: [
      '避开磁轴、光轴和矮轴；插轴前先看一眼底部两根铜脚是否笔直再垂直按下',
    ],
    modelUrl: './models/mx_switch.glb',
    inspectScale: 5.0,
  },
  keycaps: {
    id: 'keycaps',
    name: '6K 定制键帽组',
    subtitle: '1u×4 (F带盲点) + 2.25u LShift + 2.75u 凸面短空格',
    category: '机械大键与轴帽',
    qty: '6 颗',
    budget: '自备 / 另购 ¥10~18',
    materialOrSpec: '标准十字菊花 · 推荐 PBT 磨砂原厂/XDA 高度',
    bomKeyword: 'PBT 散卖补键 2.75u 凸面短空格 2.25u',
    highlights: [
      'Space 采用 2.75u 凸面短空格，拇指边缘按压不硌手，与 D 键中心严格遵循标准 4.25u 偏移',
      'F 键带触觉盲点条，闭眼盲操一秒归位 ASDF',
    ],
    tips: [
      '2.75u 短空格在淘宝搜“增补键帽 2.75u 凸面空格”可几块钱单颗买到',
    ],
    modelUrl: './models/keycap_275u_convex.glb',
    inspectScale: 2.5,
  },
  hardware: {
    id: 'hardware',
    name: '螺丝、硬币配重与防滑脚垫',
    subtitle: '5× M2×6 自攻丝 · 84× 一角硬币 · 6× Ø15×2mm 圆脚垫',
    category: '配重与五金',
    qty: '整套五金',
    budget: '¥5~7（硬币为等值流通货币 ¥0 损耗）',
    materialOrSpec: 'M2×6 带垫自攻螺丝 + 圆形黑色扁平 15×2mm 3M 硅胶垫',
    bomKeyword: 'M2x6 带垫自攻螺丝 / 圆形防滑硅胶脚垫 黑色 扁平 15mm 厚2mm 3M背胶',
    highlights: [
      '6 粒 Ø15×2mm 硅胶圆脚垫直接嵌入底壳 1.0mm 沉槽，免剪刀、零露胶',
      '新 1 角不锈钢硬币（Ø19×1.67mm / 3.2g）每 6~7 枚用美纹纸裹紧，12 摞轻松配重 ~269g',
    ],
    tips: [
      '黄金配重区间 150g~280g（整机约 400g~530g），狂打不位移且跌落不易崩扣',
    ],
    modelUrl: './models/screw_m2.glb',
    inspectScale: 8.0,
  },
};

export const PART_LIST: PartSpec[] = Object.values(PART_CATALOG);
