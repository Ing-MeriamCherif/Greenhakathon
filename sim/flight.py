"""Drone flight: point-mass kinematics with speed, acceleration and yaw-rate limits, line tracking, wind gusts,
GNSS / barometer / compass errors, battery, and camera triggers by distance along each survey line.

The camera sees the ground from the TRUE pose. The ground station only knows the ESTIMATED pose (GNSS, barometer,
compass), and geo-references detections with it, as on a real drone.
"""
import math
from dataclasses import dataclass, field

import numpy as np

from .config import Drone, MissionParams
from .plan import Plan


class OU:
    """Ornstein-Uhlenbeck process: correlated noise with standard deviation sigma and correlation time tau."""

    def __init__(self, sigma: float, tau: float, rng: np.random.Generator, dim: int = 1):
        self.sigma, self.tau, self.rng = sigma, tau, rng
        self.x = rng.normal(0, sigma, dim) if sigma > 0 else np.zeros(dim)

    def step(self, dt: float) -> np.ndarray:
        if self.sigma <= 0:
            return self.x
        a = math.exp(-dt / self.tau)
        self.x = a * self.x + self.sigma * math.sqrt(1 - a * a) * self.rng.normal(0, 1, self.x.shape)
        return self.x


@dataclass
class Trigger:
    line: int
    index: int                   # trigger index within the line
    seq: int                     # capture number in the mission
    true_pose: dict              # x, y, z, yaw (deg), speed
    est_pose: dict               # what GNSS / barometer / compass report
    t: float                     # mission time (s)


@dataclass
class State:
    t: float = 0.0
    pos: np.ndarray = field(default_factory=lambda: np.zeros(3))
    vel: np.ndarray = field(default_factory=lambda: np.zeros(3))     # ground velocity
    yaw: float = 0.0                                                  # deg, 0 = +x, 90 = +y (down)
    battery_wh: float = 0.0                                           # used
    phase: str = "ground"
    wp: int = 0
    done: bool = False
    rth: bool = False
    hold: bool = False                                                # held by the board (adaptive policy)


class Flight:
    def __init__(self, plan: Plan, p: MissionParams, drone: Drone = Drone()):
        self.plan, self.p, self.d = plan, p, drone
        self.rng = np.random.default_rng(p.seed)
        s = p.sensors()
        self.gnss = OU(s.gnss_sigma_m, s.gnss_tau_s, self.rng, 2)
        self.baro = OU(s.baro_sigma_m, 5.0, self.rng)
        self.compass = OU(s.yaw_sigma_deg, 3.0, self.rng)
        self.gust = OU(p.gust_ms, 2.5, self.rng, 2)
        self.zjit = OU(0.08, 1.5, self.rng)
        a = math.radians(p.wind_dir_deg)
        self.wind_mean = np.array([math.cos(a), math.sin(a)]) * p.wind_ms
        self.wps = plan.waypoints()
        self.s = State(pos=np.array([self.wps[0]["x"], self.wps[0]["y"], 0.0]))
        self.speed_cap = p.speed_ms
        self.next_trig = 0                       # index in the current line's trigger list
        self.seq = 0
        self.dist_m = 0.0
        self.cross_err = 0.0

    # ------------------------------------------------------------------ helpers
    @property
    def battery_pct(self) -> float:
        return max(0.0, 100.0 * (1 - self.s.battery_wh / self.d.battery_wh))

    def wind(self) -> np.ndarray:
        return self.wind_mean + self.gust.x

    def est_pose(self) -> dict:
        e = self.gnss.x
        return {"x": float(self.s.pos[0] + e[0]), "y": float(self.s.pos[1] + e[1]),
                "z": float(max(self.s.pos[2] + self.baro.x[0], 0.5)), "yaw": float(self.s.yaw + self.compass.x[0])}

    def true_pose(self) -> dict:
        return {"x": float(self.s.pos[0]), "y": float(self.s.pos[1]), "z": float(self.s.pos[2]),
                "yaw": float(self.s.yaw), "speed": float(np.linalg.norm(self.s.vel[:2]))}

    def _go_home(self):
        """Low battery: skip the remaining lines, fly back and land."""
        self.s.rth = True
        self.s.wp = len(self.wps) - 2

    # ------------------------------------------------------------------ one step
    def step(self, dt: float) -> list[Trigger]:
        s, d = self.s, self.d
        if s.done:
            return []
        s.t += dt
        for n in (self.gnss, self.baro, self.compass, self.gust, self.zjit):
            n.step(dt)
        if not s.rth and self.battery_pct < d.rth_battery_pct:
            self._go_home()
        a, b = self.wps[max(s.wp - 1, 0)], self.wps[s.wp]
        s.phase = b["kind"]
        trig: list[Trigger] = []
        target = np.array([b["x"], b["y"], b["z"]])
        if b["kind"] in ("climb", "descend", "ground"):
            dz = b["z"] - s.pos[2]
            vz = math.copysign(min(2.0, abs(dz) / max(dt, 1e-3), math.sqrt(2 * 1.5 * abs(dz))), dz)
            s.vel = np.array([0.0, 0.0, vz]); s.pos = s.pos + s.vel * dt
            if abs(dz) < 0.05:
                s.pos[2] = b["z"]; s.vel[:] = 0
                self._advance()
        else:
            seg = np.array([b["x"] - a["x"], b["y"] - a["y"]]); L = float(np.linalg.norm(seg))
            u = seg / L if L > 1e-6 else np.array([1.0, 0.0])
            rel = s.pos[:2] - np.array([a["x"], a["y"]])
            along = float(rel @ u); cross = rel - along * u
            self.cross_err = float(np.linalg.norm(cross))
            remaining = L - along
            vmax = self.speed_cap if b["kind"] == "survey" else min(d.max_speed_ms, 6.0)
            if s.hold:
                vmax = 0.0
            v_brake = math.sqrt(max(2 * d.max_accel_ms2 * max(remaining, 0.0), 0.0))
            v_cmd = min(vmax, v_brake)
            cmd = u * v_cmd - 1.2 * cross                     # line tracking: pull back onto the line
            # acceleration-limited response; gusts push the drone until the controller catches up
            dv = cmd - s.vel[:2]
            lim = d.max_accel_ms2 * dt
            n = float(np.linalg.norm(dv))
            if n > lim:
                dv *= lim / n
            s.vel[:2] = s.vel[:2] + dv
            ground = s.vel[:2] + 0.25 * self.gust.x          # residual gust push, corrected by the line tracking
            s.pos[:2] = s.pos[:2] + ground * dt
            s.pos[2] = b["z"] + self.zjit.x[0]
            self.dist_m += float(np.linalg.norm(ground * dt))
            # yaw: face along the line (camera long side across the track), rate-limited, compass jitter elsewhere
            want = math.degrees(math.atan2(u[1], u[0]))
            dyaw = (want - s.yaw + 180) % 360 - 180
            s.yaw += max(-d.max_yaw_rate_dps * dt, min(d.max_yaw_rate_dps * dt, dyaw))
            # camera triggers by distance along the survey line
            if b["kind"] == "survey" and not s.rth:
                line = self.plan.lines[b["line"]]
                new_along = float((s.pos[:2] - np.array([a["x"], a["y"]])) @ u)
                while self.next_trig < len(line.triggers):
                    tx = line.triggers[self.next_trig]
                    t_along = abs(tx - a["x"])
                    if new_along >= t_along:
                        trig.append(Trigger(b["line"], self.next_trig, self.seq, self.true_pose(), self.est_pose(), s.t))
                        self.seq += 1; self.next_trig += 1
                    else:
                        break
            if remaining < 0.05 and float(np.linalg.norm(s.vel[:2])) < 0.15:
                s.vel[:2] = 0; s.pos[:2] = target[:2]
                self._advance()
        # power: hover + drag (airspeed), climbs cost extra
        air = float(np.linalg.norm(s.vel[:2] - self.wind()))
        if s.pos[2] > 0.05 or s.phase in ("climb",):
            pw = d.hover_power_w + d.drag_power_w_per_ms2 * air * air + 8.0 * max(s.vel[2], 0.0)
            s.battery_wh += pw * dt / 3600
        return trig

    def _advance(self):
        s = self.s
        s.wp += 1
        self.next_trig = 0
        if s.wp >= len(self.wps):
            s.done = True; s.phase = "landed"; s.wp = len(self.wps) - 1

    def next_trigger_distance(self) -> float | None:
        """Distance to the next camera trigger on the current survey line (None when not on a survey line)."""
        b = self.wps[self.s.wp]
        if b["kind"] != "survey" or self.s.rth:
            return None
        line = self.plan.lines[b["line"]]
        if self.next_trig >= len(line.triggers):
            return None
        return abs(line.triggers[self.next_trig] - self.s.pos[0])

    def telemetry(self) -> dict:
        s = self.s
        e = self.est_pose()
        return {"t": round(s.t, 2), "phase": s.phase, "wp": s.wp, "rth": s.rth, "hold": s.hold,
                "pos": [round(float(v), 3) for v in s.pos], "est": [round(e["x"], 3), round(e["y"], 3), round(e["z"], 3)],
                "yaw": round(s.yaw, 1), "speed": round(float(np.linalg.norm(s.vel[:2])), 2), "vz": round(float(s.vel[2]), 2),
                "speed_cap": round(self.speed_cap, 2), "battery_pct": round(self.battery_pct, 2),
                "wind": [round(float(v), 2) for v in self.wind()], "gnss_err_m": round(float(np.linalg.norm(self.gnss.x)), 3),
                "cross_track_m": round(self.cross_err, 3), "dist_m": round(self.dist_m, 1)}
