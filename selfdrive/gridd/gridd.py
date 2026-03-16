#!/usr/bin/env python3
"""
GridD — perception daemon (vision layer).

Consumes stereo camera frames from VisionIPC (published by v4l2d - merged stereod).
Internally runs:
  DepthMap  -> SGBM stereo XYZ (pulls from v4l2d VisionIPC)
  SceneSeg  -> foreground object mask (NPU Core 2)
  PPLiteSeg -> road mask (NPU Core 1, shared with SceneSeg)
  LazyBEV   -> lazy BEV occupancy grid

Publishes: gridObjects (cereal) at 20 Hz.
"""
from __future__ import annotations

import time
import logging
import numpy as np
import cv2

import cereal.messaging as messaging
from msgq.visionipc import VisionStreamType
from openpilot.common.realtime import Ratekeeper
from openpilot.system.hardware import HARDWARE

# EOP stereo stream IDs (extend upstream enum; match v4l2d publisher)
_STREAM_STEREO_LEFT  = 4
_STREAM_STEREO_RIGHT = 5
from openpilot.selfdrive.gridd.scene_seg import SceneSeg
from openpilot.selfdrive.gridd.pp_liteseg import PPLiteSeg
from openpilot.selfdrive.gridd.lazy_bev import LazyBEV
from openpilot.selfdrive.gridd.yolo_objdet import YoloObjectDetector, YoloSceneSegFusion
from openpilot.selfdrive.modeld.vision.vision_pilot.occupancy_grid_infer import OccupancyGrid

logger = logging.getLogger(__name__)

# Calibration / rectification is loaded from stereod's shared params or file
CALIBRATION_PATH = "/data/calibration/stereo_calibration.npz"


def _load_rectification_maps(width: int, height: int):
    """
    Load stereo rectification maps. Falls back to assumed values.
    Returns (left_map1, left_map2, right_map1, right_map2, Q).
    """
    import os
    if os.path.exists(CALIBRATION_PATH):
        try:
            cal = np.load(CALIBRATION_PATH)
            return cal['left_map1'], cal['left_map2'], cal['right_map1'], cal['right_map2'], cal['Q']
        except Exception as e:
            logger.warning("gridd: calibration load failed (%s), using assumed values", e)

    # Platform-specific stereo baseline (60mm for RK3588, 160mm for RK3576)
    f_px = 700.0
    cx, cy = width / 2.0, height / 2.0
    baseline_m = HARDWARE.get_stereo_baseline_mm() / 1000.0  # Convert mm to meters
    Q = np.float64([
        [1, 0, 0, -cx],
        [0, 1, 0, -cy],
        [0, 0, 0,  f_px],
        [0, 0, -1.0 / baseline_m, 0],
    ])
    K = np.float64([[f_px, 0, cx], [0, f_px, cy], [0, 0, 1]])
    R = np.eye(3, dtype=np.float64)
    D = np.zeros(5, dtype=np.float64)
    lm1, lm2 = cv2.initUndistortRectifyMap(K, D, R, K, (width, height), cv2.CV_32FC1)
    return lm1, lm2, lm1, lm2, Q


def _nv12_to_gray(data: bytes, width: int, height: int) -> np.ndarray:
    nv12 = np.frombuffer(data, dtype=np.uint8).reshape((height * 3 // 2, width))
    return nv12[:height]


def _nv12_to_bgr(data: bytes, width: int, height: int) -> np.ndarray:
    nv12 = np.frombuffer(data, dtype=np.uint8).reshape((height * 3 // 2, width))
    return cv2.cvtColor(nv12, cv2.COLOR_YUV2BGR_NV12)


class GridD:
    def __init__(self) -> None:
        # VisionIPC clients — road from "camerad", stereo from "stereod" (v4l2d uses both server names)
        from msgq.visionipc import VisionIpcClient
        self._vipc_road  = VisionIpcClient("camerad", VisionStreamType.VISION_STREAM_ROAD, True)
        self._vipc_left  = VisionIpcClient("stereod", _STREAM_STEREO_LEFT,  True)
        self._vipc_right = VisionIpcClient("stereod", _STREAM_STEREO_RIGHT, True)

        self.pm = messaging.PubMaster(['gridObjects', 'stereoGround'])
        self.rk = Ratekeeper(20, print_delay_threshold=None)

        # Dimensions set on first frame
        self._width: int = 0
        self._height: int = 0
        self._left_map1 = self._left_map2 = None
        self._right_map1 = self._right_map2 = None
        self._Q: np.ndarray | None = None
        self._matcher = None

        # Perception specialists (NPU Core 1: segmentation)
        self._sceneseg  = SceneSeg()
        self._ppliteseg = PPLiteSeg()
        self._bev       = LazyBEV()
        self._occ_grid  = OccupancyGrid(range_m=100.0)

        # Dual YOLO on NPU Core 2 (shared with policy model, lower priority)
        # YOLO-road: object types from forward camera
        # YOLO-stereo: object types from stereo_right (same model, different input)
        self._yolo_road   = YoloObjectDetector()
        self._yolo_stereo = YoloObjectDetector()
        self._yolo_fusion = YoloSceneSegFusion(self._yolo_road)

        # Downscale factor for SGBM (4x = fast enough for 20Hz on A76)
        self._ds = 4
        # Road frame storage (received from camerad VisionIPC)
        self._road_bgr: np.ndarray | None = None

        logger.info("GridD initialised  sceneseg=%s  ppliteseg=%s  yolo_road=%s  yolo_stereo=%s",
                    self._sceneseg.available, self._ppliteseg.available,
                    self._yolo_road.available, self._yolo_stereo.available)

    # ------------------------------------------------------------------
    def _init_geometry(self, width: int, height: int) -> None:
        if self._width == width and self._height == height:
            return
        self._width, self._height = width, height
        lm1, lm2, rm1, rm2, Q = _load_rectification_maps(width, height)
        self._left_map1, self._left_map2 = lm1, lm2
        self._right_map1, self._right_map2 = rm1, rm2
        self._Q = Q
        ds = self._ds
        self._matcher = cv2.StereoSGBM_create(
            minDisparity=0, numDisparities=160, blockSize=5,
            P1=8*3*5*5, P2=32*3*5*5,
            disp12MaxDiff=1, uniquenessRatio=10,
            speckleWindowSize=100, speckleRange=32,
            mode=cv2.SGBM_MODE_SGBM_3WAY,
        )
        logger.info("GridD geometry: %dx%d  Q ready", width, height)

    # ------------------------------------------------------------------
    def _compute_xyz(self, left_nv12: bytes, right_nv12: bytes) -> np.ndarray | None:
        """Stereo depth -> XYZ point cloud."""
        w, h, ds = self._width, self._height, self._ds
        lg = _nv12_to_gray(left_nv12, w, h)
        rg = _nv12_to_gray(right_nv12, w, h)
        lr = cv2.remap(lg, self._left_map1, self._left_map2, cv2.INTER_LINEAR)
        rr = cv2.remap(rg, self._right_map1, self._right_map2, cv2.INTER_LINEAR)
        lrs = cv2.resize(lr, (w // ds, h // ds), interpolation=cv2.INTER_LINEAR)
        rrs = cv2.resize(rr, (w // ds, h // ds), interpolation=cv2.INTER_LINEAR)
        try:
            disp_small = self._matcher.compute(lrs, rrs).astype(np.float32) / 16.0
        except Exception as e:
            logger.debug("SGBM failed: %s", e)
            return None
        disp = cv2.resize(disp_small, (w, h), interpolation=cv2.INTER_LINEAR) * ds
        return cv2.reprojectImageTo3D(disp, self._Q)

    # ------------------------------------------------------------------
    # Distance bins for road boundary sampling (meters forward from ego)
    _BOUNDARY_DISTS = [0.0, 5.0, 10.0, 15.0, 20.0, 25.0, 30.0]
    _BOUNDARY_HALF_BIN = 2.5   # ±2.5 m window around each bin
    _BOUNDARY_DEFAULT_LEFT  = -3.0  # fallback when no road points detected
    _BOUNDARY_DEFAULT_RIGHT =  3.0

    @staticmethod
    def _extract_road_boundaries(
        xyz_map: np.ndarray,
        road_mask: np.ndarray,
    ) -> tuple[list[float], list[float]]:
        """
        Extract lateral road boundaries at 7 forward distance bins.

        Args:
          xyz_map: (H, W, 3) float32 — X=lateral(+right), Y=vertical, Z=forward
          road_mask: (h, w) uint8 — 1 = road pixel (any resolution, resized here)

        Returns:
          (left_boundary, right_boundary): each a list of 7 floats [m]
          Negative = left of centre, positive = right.
        """
        h, w = xyz_map.shape[:2]
        # Resize road mask to match xyz resolution
        mask = cv2.resize(road_mask.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)

        X = xyz_map[:, :, 0]   # lateral
        Z = xyz_map[:, :, 2]   # depth (forward)

        # Filter out invalid/infinite depth values
        valid = np.isfinite(Z) & np.isfinite(X) & (Z > 0.5) & (Z < 50.0)
        road_valid = (mask > 0) & valid

        left_b: list[float] = []
        right_b: list[float] = []
        half = GridD._BOUNDARY_HALF_BIN
        for dist in GridD._BOUNDARY_DISTS:
            in_bin = road_valid & (Z >= (dist - half)) & (Z < (dist + half))
            if not np.any(in_bin):
                left_b.append(GridD._BOUNDARY_DEFAULT_LEFT)
                right_b.append(GridD._BOUNDARY_DEFAULT_RIGHT)
            else:
                x_vals = X[in_bin]
                left_b.append(float(np.percentile(x_vals, 5)))   # 5th pct → left edge
                right_b.append(float(np.percentile(x_vals, 95))) # 95th pct → right edge

        return left_b, right_b

    def _publish(self, metrics: dict, ts: int, occ_results: dict | None = None,
                 xyz_map: np.ndarray | None = None, road_mask: np.ndarray | None = None) -> None:
        # Publish gridObjects (BEV occupancy grid)
        msg = messaging.new_message('gridObjects')
        g = msg.gridObjects
        g.timestamp  = ts
        g.resolution = self._bev.resolution_m
        g.width      = self._bev.grid_w
        g.height     = self._bev.grid_h
        # origin: lateral centred, forward starts at ego (0 m)
        g.originX    = -self._bev.half_w * self._bev.resolution_m
        g.originY    = 0.0
        g.yaw        = 0.0
        g.decayTime  = self._bev.decay_time_s
        g.sourceFlags = 0b00000111  # bits: stereo=1, sceneseg=2, ppliteseg=4

        # Serialize the BEV occupancy grid as an OccupancyGridLayer so that
        # pathd's OccupancyGridView.from_message() can read it.
        grid = metrics.get('grid')
        if grid is not None:
            occ_uint8 = (np.clip(grid, 0.0, 1.0) * 255).astype(np.uint8)
            layers = g.init('layers', 1)
            layers[0].name     = "occupancy"
            layers[0].encoding = 0          # OccupancyGridEncoding.probability
            layers[0].data     = occ_uint8.tobytes()
            layers[0].scale    = 1.0 / 255.0
            layers[0].offset   = 0.0

        self.pm.send('gridObjects', msg)

        # Publish stereoGround (OccupancyGrid fusion results for pathd)
        ground_msg = messaging.new_message('stereoGround')
        sg = ground_msg.stereoGround
        sg.timestamp = ts
        # OccupancyGrid results
        sg.bikeHazard = bool(occ_results.get('bike_cutin_imminent', False)) if occ_results else False
        sg.drivableLimitM = float(occ_results.get('drivable_limit_m', 100.0)) if occ_results else 100.0
        sg.occupancyDetected = bool(occ_results.get('occupancy_detected', False)) if occ_results else False
        # Road boundary extraction from depth + road mask
        if xyz_map is not None and road_mask is not None:
            left_b, right_b = GridD._extract_road_boundaries(xyz_map, road_mask)
        else:
            left_b  = [GridD._BOUNDARY_DEFAULT_LEFT]  * 7
            right_b = [GridD._BOUNDARY_DEFAULT_RIGHT] * 7
        sg.leftBoundary  = left_b
        sg.rightBoundary = right_b
        sg.minGroundDistance = sg.drivableLimitM
        sg.maxGroundDistance = 100.0
        sg.groundWidth = 3.0
        sg.hasStereoDepth = True
        sg.hasSegmentation = self._ppliteseg.available
        sg.hasGroundPlane = True
        self.pm.send('stereoGround', ground_msg)

    # ------------------------------------------------------------------
    def run(self) -> None:
        # Connect VisionIPC — road (camerad) + stereo (stereod)
        while not self._vipc_road.connect(False):
            time.sleep(0.1)
        while not self._vipc_left.connect(False):
            time.sleep(0.1)
        while not self._vipc_right.connect(False):
            time.sleep(0.1)
        logger.info("GridD connected to v4l2d VisionIPC (road + stereo streams)")

        while True:
            # Non-blocking road frame poll (best-effort; stereo is the primary clock)
            buf_road = self._vipc_road.recv(timeout_ms=0)
            if buf_road is not None:
                self._road_bgr = _nv12_to_bgr(bytes(buf_road.data), buf_road.width, buf_road.height)

            buf_l = self._vipc_left.recv()
            buf_r = self._vipc_right.recv()
            if buf_l is None or buf_r is None:
                self.rk.keep_time()
                continue

            self._init_geometry(buf_l.width, buf_l.height)
            ts = int(time.monotonic() * 1e9)

            # --- Depth map: SGBM stereo → XYZ point cloud (CPU A76) ---
            xyz_map = self._compute_xyz(bytes(buf_l.data), bytes(buf_r.data))

            # --- Core 1: Segmentation on stereo_right (SceneSeg + PPLiteSeg) ---
            obj_mask: np.ndarray | None = None
            road_mask: np.ndarray | None = None
            if self._sceneseg.available or self._ppliteseg.available:
                left_bgr = _nv12_to_bgr(bytes(buf_l.data), self._width, self._height)
                left_rect = cv2.remap(left_bgr, self._left_map1, self._left_map2, cv2.INTER_LINEAR)
                if self._sceneseg.available:
                    obj_mask = self._sceneseg.infer(left_rect)
                if self._ppliteseg.available:
                    road_mask = self._ppliteseg.infer(left_rect)

            # --- Core 2: Dual YOLO (road + stereo_right, shared with policy, lower priority) ---
            yolo_road_dets: list = []
            yolo_stereo_dets: list = []
            if self._yolo_road.available and self._road_bgr is not None:
                yolo_road_dets = self._yolo_road.infer(self._road_bgr)
            if self._yolo_stereo.available:
                right_bgr = _nv12_to_bgr(bytes(buf_r.data), self._width, self._height)
                yolo_stereo_dets = self._yolo_stereo.infer(right_bgr)

            # --- OccupancyGrid analysis ---
            occ_results = None
            if xyz_map is not None and obj_mask is not None:
                occ_results = self._occ_grid.build_grid(xyz_map, road_mask or np.zeros_like(obj_mask), obj_mask)

            # --- Lazy BEV update ---
            metrics = self._bev.update(xyz_map, obj_mask, road_mask)

            # --- Publish ---
            self._publish(metrics, ts, occ_results, xyz_map=xyz_map, road_mask=road_mask)
            self.rk.keep_time()


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    GridD().run()


if __name__ == "__main__":
    main()
