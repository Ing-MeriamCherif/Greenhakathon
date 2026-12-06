"""Physical constants of the simulated mission: camera, drone, site. Every number here is an assumption stated once.

Scale: the dataset gives no altitude or ground sampling distance (GSD). Its video frames are 3840 x 1920 px and litter
items are 20-200 px wide, which fits a 4K camera at about 10 m. We fix the field at 5 mm/px; with the camera below
(82 deg horizontal field of view) that is the GSD at 11.0 m above the beach.
"""
import math
from dataclasses import asdict, dataclass, field

NAMES = ["Cardboard", "Fabrics", "Glass", "Metal", "Other", "Plastic", "Wood"]
FIELD_GSD_M = 0.005                      # metres per pixel of the survey field mosaic
TILE = 640                               # model input, and the size of the dataset tiles


@dataclass(frozen=True)
class Camera:
    width_px: int = 3840                 # 4K frame, as the dataset's video frames (long side across the track)
    height_px: int = 1920
    hfov_deg: float = 82.0               # typical small-drone wide lens
    exposure_s: float = 1 / 800          # sets the motion blur
    jpeg_quality: int = 90               # tiles are sent to the board as JPEG

    def gsd(self, altitude_m: float) -> float:
        """Ground size of one image pixel (m) at a given height above ground, nadir camera."""
        return 2 * altitude_m * math.tan(math.radians(self.hfov_deg) / 2) / self.width_px

    def altitude_for_gsd(self, gsd_m: float) -> float:
        return gsd_m * self.width_px / (2 * math.tan(math.radians(self.hfov_deg) / 2))

    def footprint(self, altitude_m: float) -> tuple[float, float]:
        """(across-track, along-track) ground size in metres."""
        g = self.gsd(altitude_m)
        return self.width_px * g, self.height_px * g

    def tiles(self) -> list[tuple[int, int]]:
        """Top-left corners of the 640 x 640 tiles the board receives (non-overlapping grid, 6 x 3 for 4K)."""
        return [(x, y) for y in range(0, self.height_px - TILE + 1, TILE) for x in range(0, self.width_px - TILE + 1, TILE)]


@dataclass(frozen=True)
class Drone:
    max_speed_ms: float = 12.0
    max_accel_ms2: float = 2.5
    max_yaw_rate_dps: float = 90.0
    battery_wh: float = 18.0             # small 4K drone class (about 249 g)
    hover_power_w: float = 32.0
    drag_power_w_per_ms2: float = 0.45   # extra power ~ k * v^2
    rth_battery_pct: float = 20.0        # return home below this


@dataclass(frozen=True)
class Sensors:
    gnss_sigma_m: float = 0.35           # standard GNSS (horizontal, 1 sigma); RTK is about 0.02
    gnss_tau_s: float = 8.0              # GNSS error drifts slowly (correlated), it is not white noise
    baro_sigma_m: float = 0.15           # height error -> scale error in geo-referencing
    yaw_sigma_deg: float = 1.0           # compass / gimbal


@dataclass(frozen=True)
class Site:
    name: str = "Plage de Monastir (simulated field)"
    origin_lat: float = 35.7795          # top-left corner of the field
    origin_lon: float = 10.8335
    heading_deg: float = 0.0             # field x axis = east


@dataclass
class MissionParams:
    altitude_m: float = 11.0
    speed_ms: float = 3.0
    side_overlap: float = 0.25
    front_overlap: float = 0.25
    wind_ms: float = 4.0                 # mean wind
    wind_dir_deg: float = 60.0           # direction the wind blows towards (0 = east, 90 = north... in field axes)
    gust_ms: float = 1.5                 # gust strength (1 sigma)
    gnss: str = "standard"               # "standard" or "rtk"
    policy: str = "adaptive"             # "adaptive": slow down so the board keeps up; "drop": fly at speed, drop frames
    queue_captures: int = 2              # captures the onboard buffer can hold
    time_scale: float = 1.0              # 1 = real time; >1 also makes the board relatively slower (fair)
    camera_realism: bool = True          # motion blur, sensor noise, exposure change, JPEG
    seed: int = 0
    conf: float = 0.25                   # detection threshold on the board
    max_tiles: int = 0                   # 0 = all tiles of each capture

    def clamp(self) -> "MissionParams":
        self.altitude_m = min(max(self.altitude_m, 6.0), 30.0)
        self.speed_ms = min(max(self.speed_ms, 0.5), Drone.max_speed_ms)
        self.side_overlap = min(max(self.side_overlap, 0.0), 0.8)
        self.front_overlap = min(max(self.front_overlap, 0.0), 0.8)
        self.wind_ms = min(max(self.wind_ms, 0.0), 12.0)
        self.gust_ms = min(max(self.gust_ms, 0.0), 6.0)
        self.gnss = self.gnss if self.gnss in ("standard", "rtk") else "standard"
        self.policy = self.policy if self.policy in ("adaptive", "drop") else "adaptive"
        self.queue_captures = int(min(max(self.queue_captures, 1), 8))
        self.time_scale = min(max(self.time_scale, 0.25), 8.0)
        self.conf = min(max(self.conf, 0.05), 0.95)
        self.max_tiles = int(max(self.max_tiles, 0))
        return self

    def sensors(self) -> Sensors:
        return Sensors(gnss_sigma_m=0.02, gnss_tau_s=30.0) if self.gnss == "rtk" else Sensors()


def describe() -> dict:
    cam = Camera()
    return {"camera": asdict(cam), "drone": asdict(Drone()), "site": asdict(Site()), "field_gsd_m": FIELD_GSD_M,
            "nominal_altitude_m": round(cam.altitude_for_gsd(FIELD_GSD_M), 2), "tile": TILE,
            "tiles_per_capture": len(cam.tiles()), "names": NAMES, "defaults": asdict(MissionParams())}
