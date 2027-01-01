export type AppMode = 'studio' | 'assembly' | 'solder' | 'inspect';
export type Edition = 'palmrest' | 'minislope' | 'compact';
export type EngraveEdition = 'palmrest' | 'minislope';
export type FinishStyle = 'matte' | 'cf' | 'satin';
export type KeycapMaterial = 'pbt' | 'frosted' | 'clear';

export type AssemblyRailId =
  | 'keycaps'
  | 'top_cover'
  | 'palm_lid'
  | 'switches'
  | 'plate'
  | 'screws'
  | 'pcb_unit'
  | 'coins'
  | 'feet';

export type SolderRailId =
  | 'rp2040'
  | 'esc_switch'
  | 'kailh_sockets'
  | 'stabilizers';

export type PartId =
  | 'top_cover'
  | 'palm_lid'
  | 'bottom_case'
  | 'plate'
  | 'pcb'
  | 'rp2040'
  | 'kailh_1511'
  | 'stab_2u'
  | 'esc_switch'
  | 'mx_switch'
  | 'keycaps'
  | 'hardware';

export interface ColorConfig {
  topCover: string;
  bottomCase: string;
  plate: string;
  pcbMask: string;
  switchStem: string;
  keycapAlpha: string;
  keycapMod: string;
  keycapSpace: string;
  engraveInfill: string;
  engraveUseAms: boolean;
  finish: FinishStyle;
  keycapMaterial: KeycapMaterial;
}

export interface EngraveConfig {
  text: string;
  sizeMm: number;
  depthMm: number;
  fontSource: 'latin' | 'cjk' | 'custom';
  customFontName?: string;
}

export interface PartSpec {
  id: PartId;
  name: string;
  subtitle: string;
  category: '3D 打印结构件' | 'PCB 与电子元件' | '机械大键与轴帽' | '配重与五金';
  qty: string;
  budget: string;
  materialOrSpec: string;
  bomKeyword: string;
  highlights: string[];
  tips: string[];
  modelUrl: string;
  /** Scale multiplier when centered on the Part Inspector turntable */
  inspectScale: number;
  /** Default euler rotation (CAD space) for best initial presentation in Inspector */
  inspectOffset?: [number, number, number];
}
