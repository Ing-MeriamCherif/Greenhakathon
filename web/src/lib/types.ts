export type Action = "MACHINE" | "HUMAN" | "PROTECT" | "RECOVER" | "CLEAN";
export type CoastClass = "sand" | "rock" | "water" | "posidonia_dead" | "posidonia_live" | "other";

export interface Cell {
  box: [number, number, number, number]; // normalised x0,y0,x1,y1
  action: Action;
  reason: string;
  n: number;
  frac: Record<CoastClass, number>;
}
export interface Litter { cls: string; conf?: number; poly: [number, number][] }
export interface DroneFrame {
  id: string; kind: string; w: number; h: number;
  coast: Record<CoastClass, number>;
  litter: Litter[];
  gt?: Litter[];       // dataset outlines (ground truth), for comparison
  src?: string;
  cells: Cell[];
}
export interface SatScene {
  id: string; date: string; w: number; h: number;
  bbox: [number, number, number, number];
  km2: { meadow: number; bare_seabed: number; deep_or_turbid: number; land: number };
}
export interface Metrics {
  coast: { val_mIoU_present_classes: number; val_pixel_acc: number; IoU: Record<string, number | null>; train_images: number; val_images: number };
  litter: {
    images: { test: number; train: number; val: number }; box_mAP50: number; mask_mAP50: number; mask_mAP50_95: number;
    mask_mAP50_95_per_class: Record<string, number>;
    operating_point: { conf: number; precision: number; recall: number; f1: number; class_accuracy_on_matches: number };
  };
  meadow: { val_mIoU: number; val_pixel_acc: number; IoU: Record<string, number>; train_chips: number; val_chips: number };
}
export interface GuardSummary {
  images: number; items: number; gt_items: number; source: string; plastic: number; plastic_share: number;
  m2: Partial<Record<Action, number>>; posidonia_protected_m2: number;
  actions_per_item: Record<Action, number>;
}
export interface CoastEyeData { drone: DroneFrame[]; featured: string; sat: SatScene[]; metrics: Metrics; guard: GuardSummary }
