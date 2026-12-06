// Messages and data of the ground station (python -m sim.server). Field metres: x right (east), y down (south).

export type Vec3 = [number, number, number];

export interface Pose { x: number; y: number; z: number; yaw: number; speed?: number }

export interface StationConfig {
  camera: { width_px: number; height_px: number; hfov_deg: number; exposure_s: number; jpeg_quality: number };
  drone: { max_speed_ms: number; battery_wh: number; rth_battery_pct: number };
  field_gsd_m: number;
  nominal_altitude_m: number;
  tiles_per_capture: number;
  names: string[];
  defaults: MissionParams;
  field: {
    width_px: number; height_px: number; gsd_m: number; width_m: number; height_m: number; cols: number; rows: number;
    site: { name: string; origin_lat: number; origin_lon: number; heading_deg: number };
    counts: Record<string, number>; source: string;
  };
  hd?: { tile_px: number; cols: number; rows: number };
  gt: { id: number; cls: number; poly: [number, number][]; cx: number; cy: number }[];
  model: { file: string; sha256: string; size_mb: number; params_M?: number; GFLOPs_640?: number };
  station: { host: string; lan: string[]; port: number | null };
}

export interface MissionParams {
  altitude_m: number; speed_ms: number; side_overlap: number; front_overlap: number;
  wind_ms: number; wind_dir_deg: number; gust_ms: number; gnss: "standard" | "rtk";
  policy: "adaptive" | "drop"; queue_captures: number; time_scale: number; camera_realism: boolean;
  seed: number; conf: number; max_tiles: number;
}

export interface Waypoint { x: number; y: number; z: number; kind: string; line?: number }

export interface Plan {
  field_w_m: number; field_h_m: number; altitude_m: number; speed_ms: number;
  footprint_across_m: number; footprint_along_m: number; line_spacing_m: number; trigger_spacing_m: number;
  home: [number, number];
  lines: { y: number; x_start: number; x_end: number; triggers: number[] }[];
  captures: number; waypoints: Waypoint[]; path_length_m: number; tiles_per_capture: number; tiles_total: number;
  capture_interval_s: number; required_tiles_per_s: number; est_duration_s: number;
  board_capture_s?: number; board_max_speed_ms?: number;
}

export interface Telemetry {
  t: number; phase: string; wp: number; rth: boolean; hold: boolean;
  pos: Vec3; est: Vec3; yaw: number; speed: number; vz: number; speed_cap: number; battery_pct: number;
  wind: [number, number]; gnss_err_m: number; cross_track_m: number; dist_m: number;
  queue?: number; rendering?: number; board?: boolean;
}

export type CaptureStatus = "rendering" | "queued" | "processing" | "done" | "partial" | "dropped";

export interface CaptureInfo {
  seq: number; line: number; index: number; t: number; status: CaptureStatus;
  true_pose: Pose; est_pose: Pose; reg_pose: Pose;
  registration: { applied?: boolean; dx_m?: number; dy_m?: number; dyaw_deg?: number; inliers?: number; overlap_px?: number };
  footprint_m: [number, number][]; footprint_est_m: [number, number][];
  tiles: number | null; tiles_done: number; tiles_failed: number; n_dets: number; post_flight: boolean;
  wait_s: number | null; proc_s: number | null;
  thumb?: string;
}

export interface TileResult {
  seq: number; tile: number; u: number; v: number;
  ms: Record<string, number>;
  dets: { c: number; s: number; b: [number, number, number, number] }[];
}

export interface MapItem {
  id: number; cls: number; name: string; score: number; views: number; n_dets: number;
  cx: number; cy: number; x_m: number; y_m: number; lon: number; lat: number; area_m2: number;
  poly: [number, number][];
}

export interface BoardInfo {
  id: string; kind: "remote" | "reference"; alive: boolean; is_reference: boolean; ip?: string | null;
  model_ok: boolean; model_verified: boolean; backend?: string;
  device?: { name?: string; platform?: string; cores?: number; ram_mb?: number; runtime?: string; ua?: string; memory_gb?: number };
  connected_at?: number; last_seen?: number; extra?: Record<string, unknown>;
  tiles: number; lat_p50_ms: number | null; lat_p95_ms: number | null; rtt_p50_ms: number | null; rtt_p95_ms: number | null; fps: number | null;
}

export interface BoardsState { boards: BoardInfo[]; active: string | null; selected: string | null }

export interface Preflight {
  board: BoardInfo; tiles: number; error: string | null; lat_p50_ms: number | null; lat_p95_ms: number | null; rtt_p50_ms: number | null;
}

export interface Score {
  tolerance_m: number; gt_in_field: number; gt_in_processed_ground: number; gt_missed_by_coverage: number;
  map_items: number; tp: number; fp: number; fn: number; precision: number | null; recall: number | null; f1: number;
  class_accuracy: number | null; class_aware_recall: number | null;
  geo_error_m: { mean: number | null; p95: number | null }; count_error: number;
  per_class: Record<string, { gt: number; mapped: number; found: number; found_right_class: number; recall: number | null; class_recall: number | null }>;
  matches: { item: number; gt: number; dist_m: number }[]; missed_gt: number[]; false_items: number[];
}

export interface Summary {
  id: string; status: string; error: string | null; params: MissionParams;
  plan: Omit<Plan, "waypoints" | "lines">;
  flight: { duration_s: number; distance_m: number; battery_used_pct: number; rth: boolean; max_cross_track_m: number | null;
    mean_gnss_err_m: number | null; board_offline_s: number; wall_s: number };
  captures: { total: number; done: number; dropped: number; unfinished: number; post_flight: number; tiles_processed: number };
  board: { used: BoardInfo[]; final: BoardInfo | null; tile_total_ms: { p50: number | null; p95: number | null };
    tile_infer_ms: { p50: number | null; p95: number | null }; capture_s: { p50: number | null; p95: number | null };
    sustainable_speed_ms: number | null; reference_only: boolean };
  coverage: { processed: number; imaged: number };
  registration: { applied: number; captures: number; mean_shift_m: number | null };
  map: { items: number; detections: number; by_class: Record<string, number> };
  score: Score;
}

export interface MissionSnapshot {
  id: string; status: string; error: string | null; params: MissionParams; plan: Plan; telemetry: Telemetry;
  captures: CaptureInfo[]; items: MapItem[]; board: BoardInfo | null; queue: number; summary: Summary | null;
}

export interface LogLine { t: number; kind: "info" | "warn" | "error" | "ok"; text: string }
