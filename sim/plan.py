"""Survey plan: parallel flight lines over the field (lawnmower), camera triggers by distance, and what the board must
sustain. Coordinates are field metres: x to the right (east), y down (south), origin at the field's top-left corner.
"""
import math
from dataclasses import asdict, dataclass, field

from .config import Camera, Drone, MissionParams


@dataclass
class Line:
    y: float
    x_start: float               # where the drone enters the line (run-up included)
    x_end: float
    triggers: list[float]        # x of each camera trigger, in flying order


@dataclass
class Plan:
    field_w_m: float
    field_h_m: float
    altitude_m: float
    speed_ms: float
    footprint_across_m: float
    footprint_along_m: float
    line_spacing_m: float
    trigger_spacing_m: float
    home: tuple[float, float]
    lines: list[Line] = field(default_factory=list)

    @property
    def captures(self) -> int:
        return sum(len(l.triggers) for l in self.lines)

    def waypoints(self) -> list[dict]:
        """Take-off, every line in boustrophedon order, return, landing. kind: climb, transit, survey, descend."""
        hx, hy = self.home; z = self.altitude_m
        wps = [{"x": hx, "y": hy, "z": 0.0, "kind": "ground"}, {"x": hx, "y": hy, "z": z, "kind": "climb"}]
        for i, l in enumerate(self.lines):
            wps.append({"x": l.x_start, "y": l.y, "z": z, "kind": "transit", "line": i})
            wps.append({"x": l.x_end, "y": l.y, "z": z, "kind": "survey", "line": i})
        wps.append({"x": hx, "y": hy, "z": z, "kind": "transit"})
        wps.append({"x": hx, "y": hy, "z": 0.0, "kind": "descend"})
        return wps

    def path_length_m(self) -> float:
        w = self.waypoints()
        return sum(math.dist((a["x"], a["y"], a["z"]), (b["x"], b["y"], b["z"])) for a, b in zip(w, w[1:]))

    def capture_interval_s(self, speed_ms: float | None = None) -> float:
        return self.trigger_spacing_m / (speed_ms or self.speed_ms)

    def max_speed_for(self, seconds_per_capture: float) -> float:
        """Fastest speed at which a board that needs `seconds_per_capture` keeps up (no frame dropped)."""
        return self.trigger_spacing_m / max(seconds_per_capture, 1e-6)

    def to_dict(self, tiles_per_capture: int) -> dict:
        d = asdict(self)
        d["captures"] = self.captures
        d["waypoints"] = self.waypoints()
        d["path_length_m"] = round(self.path_length_m(), 1)
        d["tiles_per_capture"] = tiles_per_capture
        d["tiles_total"] = tiles_per_capture * self.captures
        d["capture_interval_s"] = round(self.capture_interval_s(), 3)
        d["required_tiles_per_s"] = round(tiles_per_capture / self.capture_interval_s(), 2)
        d["est_duration_s"] = round(estimate_duration(self), 1)
        return d


def _spread(lo: float, hi: float, step: float) -> list[float]:
    """Evenly spaced positions from lo to hi, at most `step` apart (one position if hi <= lo)."""
    if hi <= lo:
        return [(lo + hi) / 2]
    n = math.ceil((hi - lo) / step - 1e-9) + 1
    return [lo + i * (hi - lo) / (n - 1) for i in range(n)]


def make_plan(field_w_m: float, field_h_m: float, p: MissionParams, cam: Camera = Camera(), drone: Drone = Drone()) -> Plan:
    across, along = cam.footprint(p.altitude_m)
    side = across * (1 - p.side_overlap)
    front = along * (1 - p.front_overlap)
    ys = _spread(across / 2, field_h_m - across / 2, side)
    xs = _spread(along / 2, field_w_m - along / 2, front)
    runup = p.speed_ms ** 2 / (2 * drone.max_accel_ms2) + 1.0      # reach survey speed before the first trigger
    plan = Plan(field_w_m, field_h_m, p.altitude_m, p.speed_ms, across, along,
                (ys[1] - ys[0]) if len(ys) > 1 else 0.0, (xs[1] - xs[0]) if len(xs) > 1 else along,
                home=(-6.0, field_h_m + 4.0))
    for i, y in enumerate(ys):
        fwd = i % 2 == 0
        trig = xs if fwd else xs[::-1]
        start = trig[0] - runup if fwd else trig[0] + runup
        end = trig[-1] + runup if fwd else trig[-1] - runup
        plan.lines.append(Line(y=y, x_start=start, x_end=end, triggers=list(trig)))
    return plan


def estimate_duration(plan: Plan, drone: Drone = Drone(), climb_ms: float = 2.0) -> float:
    """Flight time if every leg starts and ends at rest (trapezoidal speed profile) and the board never slows it."""
    t = 0.0
    w = plan.waypoints()
    for a, b in zip(w, w[1:]):
        d = math.dist((a["x"], a["y"]), (b["x"], b["y"]))
        if d < 1e-6:
            t += abs(b["z"] - a["z"]) / climb_ms
            continue
        v = plan.speed_ms if b["kind"] == "survey" else min(drone.max_speed_ms, 6.0)
        a_ = drone.max_accel_ms2
        d_acc = v * v / a_
        t += (2 * math.sqrt(d / a_)) if d < d_acc else (d - d_acc) / v + 2 * v / a_
    return t
