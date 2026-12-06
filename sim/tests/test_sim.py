"""Unit tests of the simulator's geometry, mapping and scoring (no board, no field files needed)."""
import math

import cv2
import numpy as np
import pytest

from sim import camera as camlib
from sim.board import pack_tile, unpack_tile
from sim.config import FIELD_GSD_M, Camera, MissionParams
from sim.flight import Flight
from sim.geo import MapBuilder, decode_mask, encode_mask, field_to_lonlat, overlap
from sim.plan import make_plan
from sim.register import Registrar
from sim.score import Coverage, score

CAM = Camera()
NOMINAL = CAM.altitude_for_gsd(FIELD_GSD_M)


def textured_field(w=4480, h=2240, seed=0):
    """Random but structured ground (blobs + noise) so phase correlation has something to lock on."""
    rng = np.random.default_rng(seed)
    img = cv2.resize(rng.integers(0, 255, (h // 40, w // 40, 3), dtype=np.uint8), (w, h), interpolation=cv2.INTER_CUBIC)
    img = cv2.add(img, rng.integers(0, 40, (h, w, 3), dtype=np.uint8))
    for _ in range(300):
        c = (int(rng.integers(0, w)), int(rng.integers(0, h)))
        cv2.circle(img, c, int(rng.integers(5, 40)), tuple(int(v) for v in rng.integers(0, 255, 3)), -1)
    return img


def test_gsd_matches_field_at_nominal_altitude():
    assert CAM.gsd(NOMINAL) == pytest.approx(FIELD_GSD_M, rel=1e-9)
    across, along = CAM.footprint(NOMINAL)
    assert across == pytest.approx(CAM.width_px * FIELD_GSD_M)
    assert along == pytest.approx(CAM.height_px * FIELD_GSD_M)
    assert len(CAM.tiles()) == 18


def test_plan_covers_the_field():
    p = MissionParams(altitude_m=NOMINAL, speed_ms=3, side_overlap=0.25, front_overlap=0.25)
    plan = make_plan(44.8, 22.4, p, CAM)
    across, along = CAM.footprint(NOMINAL)
    ys = [l.y for l in plan.lines]
    assert ys[0] - across / 2 <= 1e-9 and ys[-1] + across / 2 >= 22.4 - 1e-9
    assert all(b - a <= across * 0.75 + 1e-9 for a, b in zip(ys, ys[1:]))
    for l in plan.lines:
        xs = sorted(l.triggers)
        assert xs[0] - along / 2 <= 1e-9 and xs[-1] + along / 2 >= 44.8 - 1e-9
        assert all(b - a <= along * 0.75 + 1e-9 for a, b in zip(xs, xs[1:]))
    assert plan.max_speed_for(2.0) == pytest.approx(plan.trigger_spacing_m / 2.0)


def test_camera_affine_centre_and_heading():
    pose = {"x": 10.0, "y": 5.0, "z": NOMINAL, "yaw": 0.0}
    M = camlib.cam_to_field(pose, CAM)
    centre = M @ np.array([CAM.width_px / 2, CAM.height_px / 2, 1])
    assert centre == pytest.approx([10 / FIELD_GSD_M, 5 / FIELD_GSD_M])
    top = M @ np.array([CAM.width_px / 2, 0, 1])          # top of the image = forward = +x at yaw 0
    assert top[0] > centre[0] and top[1] == pytest.approx(centre[1])
    right = M @ np.array([CAM.width_px, CAM.height_px / 2, 1])   # right of the drone = +y (down) at yaw 0
    assert right[1] > centre[1]


def test_capture_reproduces_the_field_at_nominal_scale():
    f = textured_field()
    pose = {"x": 11.2, "y": 5.6, "z": NOMINAL, "yaw": 0.0}
    img = camlib.capture(f, pose, CAM, realism=False)
    M = camlib.cam_to_field(pose, CAM)
    u, v = 1000, 700
    x, y = M @ np.array([u, v, 1])
    assert np.abs(img[v, u].astype(int) - f[int(round(y)), int(round(x))].astype(int)).max() <= 30


def test_mask_round_trip_and_tile_packing():
    rng = np.random.default_rng(1)
    m = rng.random((37, 53)) > 0.5
    assert (decode_mask(encode_mask(m, 3, 4)) == m).all()
    h, body = unpack_tile(pack_tile({"type": "tile", "id": "x"}, b"\xff\xd8abc"))
    assert h["id"] == "x" and body == b"\xff\xd8abc"


def test_registration_removes_the_gnss_shift():
    f = textured_field()
    reg = Registrar(f.shape[1], f.shape[0], CAM, FIELD_GSD_M)
    p1 = {"x": 12.0, "y": 6.0, "z": NOMINAL, "yaw": 0.0}
    reg.register(camlib.capture(f, p1, CAM, realism=False), p1)            # anchor, no error
    true2 = {"x": 18.0, "y": 6.0, "z": NOMINAL, "yaw": 0.0}
    est2 = {**true2, "x": true2["x"] + 0.40, "y": true2["y"] - 0.25, "yaw": 1.5}   # GNSS 0.47 m, compass 1.5 deg
    corrected, info = reg.register(camlib.capture(f, true2, CAM, realism=False), est2)
    assert info["applied"], info
    assert math.hypot(corrected["x"] - true2["x"], corrected["y"] - true2["y"]) < 0.05
    assert abs(corrected["yaw"] - true2["yaw"]) < 0.2


def test_flight_triggers_every_planned_capture():
    p = MissionParams(altitude_m=NOMINAL, speed_ms=4, wind_ms=3, gust_ms=1, seed=3)
    plan = make_plan(44.8, 22.4, p, CAM)
    fl = Flight(plan, p)
    trig = []
    for _ in range(20000):
        trig += fl.step(0.05)
        if fl.s.done:
            break
    assert fl.s.done and not fl.s.rth
    assert len(trig) == plan.captures
    assert [t.seq for t in trig] == list(range(plan.captures))
    for t in trig:                                  # captured on the line, at survey height, near the trigger point
        line = plan.lines[t.line]
        assert abs(t.true_pose["y"] - line.y) < 1.0
        assert abs(t.true_pose["x"] - line.triggers[t.index]) < 0.5
        assert abs(t.true_pose["z"] - NOMINAL) < 0.5


def _det(mb, poly, cls=5, score=0.9, cap=0, tile=0):
    from sim.geo import Detection
    return Detection(cap, tile, cls, score, np.array(poly, float), False)


def test_map_merges_the_same_object_seen_twice_and_keeps_neighbours_apart():
    mb = MapBuilder(CAM, 8960, 4480, shift_tol_m=1.0)
    sq = np.array([[0, 0], [60, 0], [60, 40], [0, 40]], float)
    mb.add([_det(mb, sq + [1000, 1000], cap=0)])
    mb.add([_det(mb, sq + [1010, 1004], cap=1)])          # same object, small shift: overlap rule
    mb.add([_det(mb, sq + [1090, 1060], cap=2)])          # same shape 0.5 m away: GNSS shift rule
    assert len(mb.items) == 1 and mb.items[0].views() == 3
    mb.add([_det(mb, np.array([[0, 0], [200, 0], [200, 10], [0, 10]], float) + [1030, 1100], cap=3)])
    assert len(mb.items) == 2                             # a different shape nearby stays a separate item


def test_overlap_and_lonlat():
    a = np.array([[0, 0], [10, 0], [10, 10], [0, 10]], float)
    iou, cont = overlap(a, a + [5, 0])
    assert iou == pytest.approx(1 / 3, abs=0.06) and cont == pytest.approx(0.5, abs=0.08)
    site = {"origin_lat": 35.0, "origin_lon": 10.0, "heading_deg": 0.0}
    lon, lat = field_to_lonlat(100.0, 50.0, site)
    assert lon > 10.0 and lat < 35.0
    assert math.radians(lat - 35.0) * 6378137.0 == pytest.approx(-50.0, rel=1e-6)


def test_score_counts_coverage_and_matches():
    cov = Coverage(2000, 2000)
    cov.add(np.array([[0, 0], [1000, 0], [1000, 1000], [0, 1000]], float), processed=True)
    gt = [{"id": 0, "cls": 5, "cx": 100, "cy": 100}, {"id": 1, "cls": 2, "cx": 500, "cy": 500},
          {"id": 2, "cls": 5, "cx": 1500, "cy": 1500}]                      # the last one is not covered
    items = [{"id": 0, "cls": 5, "cx": 120, "cy": 100}, {"id": 1, "cls": 5, "cx": 900, "cy": 900}]
    s = score(items, gt, cov, FIELD_GSD_M, gnss_sigma_m=0.35)
    assert s["gt_in_processed_ground"] == 2 and s["gt_missed_by_coverage"] == 1
    assert s["tp"] == 1 and s["fp"] == 1 and s["fn"] == 1 and s["class_accuracy"] == 1.0
