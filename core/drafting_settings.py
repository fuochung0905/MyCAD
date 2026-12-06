# -*- coding: utf-8 -*-
"""
MyCAD Drafting Settings & Cursor Constraints Engine
Implements the core mathematical models of AutoCAD Display & Cursor Control:
1. Display Grid & Adaptive Spacing (F7 / GRID)
2. Snap Mode: Position Quantization (F9 / SNAP)
   P' = P0 + round((P - P0) / S) * S
3. Ortho Mode: Direction Constraint (F8 / ORTHO)
   Constrains movement to principal orthogonal axes (X, Y, Z)
4. Polar Tracking: Angular Constraint (F10 / POLAR)
   P' = P0 + r * (cos theta, sin theta) with incremental angles Delta_theta
5. Object Snap (OSNAP / F3): Geometric Feature Extraction
   Endpoint, Midpoint, Center, Geometric Center, Intersection, Nearest
   Distance aperture metric: d = sqrt((xc - xf)^2 + (yc - yf)^2)
6. Object Snap Tracking (OTRACK / F11): Alignment Reference Rays
   L(t) = P1 + t * d
7. Dynamic UCS (DUCS / F6): Automatic Workplane Alignment to 3D Faces
8. Dynamic Input (DYNMODE / F12): Real-time Cursor Tooltip HUD
9. Selection Cycling (SELECTIONCYCLING / Ctrl+W): Overlapping Entity Cycling
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional, List, Tuple, Dict, Any
import numpy as np


class SnapType(Enum):
    NONE = auto()
    ENDPOINT = auto()        # Green Square
    MIDPOINT = auto()        # Green Triangle
    CENTER = auto()          # Green Circle
    GEOMETRIC_CENTER = auto()# Green Circle with X
    INTERSECTION = auto()    # Green X / Cross
    NEAREST = auto()         # Green Hourglass / Bowtie
    PERPENDICULAR = auto()   # Green Right-Angle
    TANGENT = auto()         # Green Circle with Tangent Line


@dataclass
class SnapResult:
    """Stores the active snap candidate."""
    snap_type: SnapType = SnapType.NONE
    world_pos: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=np.float32))
    screen_pos: np.ndarray = field(default_factory=lambda: np.zeros(2, dtype=np.float32))
    dist_screen_px: float = float("inf")
    obj_id: int = 0
    description: str = ""


@dataclass
class PolarGuide:
    """Stores polar tracking guide ray."""
    is_active: bool = False
    base_pt: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=np.float32))
    direction: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=np.float32))
    angle_deg: float = 0.0
    distance: float = 0.0


@dataclass
class DynamicUCSPlane:
    """Dynamic UCS coordinate system aligned to a picked 3D face."""
    is_active: bool = False
    origin: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=np.float32))
    normal: np.ndarray = field(default_factory=lambda: np.array([0.0, 1.0, 0.0], dtype=np.float32))
    u_axis: np.ndarray = field(default_factory=lambda: np.array([1.0, 0.0, 0.0], dtype=np.float32))
    v_axis: np.ndarray = field(default_factory=lambda: np.array([0.0, 0.0, 1.0], dtype=np.float32))
    obj_id: int = 0
    face_idx: int = -1
    face_vertices: Optional[np.ndarray] = None


class DraftingSettings:
    """
    Central Manager for AutoCAD Drafting Settings and Cursor Constraints.
    """

    def __init__(self):
        # 1. Grid & Snap (F7 / F9)
        self.grid_enabled: bool = True               # F7
        self.snap_enabled: bool = False              # F9
        self.snap_spacing: float = 2.5               # Position Quantization Step
        self.grid_adaptive: bool = True

        # 2. Ortho & Polar (F8 / F10)
        self.ortho_enabled: bool = False             # F8 (Direction constraint)
        self.polar_enabled: bool = False             # F10 (Angular constraint)
        self.polar_increment_deg: float = 15.0       # Standard 15 deg increments
        self.polar_tolerance_deg: float = 3.5

        # 3. Object Snap & Tracking (F3 / F11)
        self.osnap_enabled: bool = True              # F3 (Geometric feature constraint)
        self.otrack_enabled: bool = True             # F11 (Alignment tracking rays)
        self.osnap_aperture_px: float = 16.0         # Screen-space snap radius

        # Active OSNAP modes
        self.osnap_modes: Dict[SnapType, bool] = {
            SnapType.ENDPOINT: True,
            SnapType.MIDPOINT: True,
            SnapType.CENTER: True,
            SnapType.GEOMETRIC_CENTER: True,
            SnapType.INTERSECTION: True,
            SnapType.NEAREST: True,
        }

        # 4. Dynamic UCS & Dynamic Input (F6 / F12)
        self.ducs_enabled: bool = True               # F6 (Dynamic 3D workplane)
        self.dyn_enabled: bool = True                # F12 (Floating HUD input)

        # 5. Selection Cycling (Ctrl+W)
        self.selection_cycling: bool = True          # Ctrl+W

        # Runtime State
        self.active_snap: Optional[SnapResult] = None
        self.active_polar: Optional[PolarGuide] = None

    @property
    def cycling_enabled(self) -> bool:
        return self.selection_cycling

    @cycling_enabled.setter
    def cycling_enabled(self, val: bool):
        self.selection_cycling = bool(val)
        self.active_ducs: DynamicUCSPlane = DynamicUCSPlane()
        self.acquired_track_pts: List[np.ndarray] = []  # OTRACK acquired reference points

    # -----------------------------------------------------------------------
    # 1. Position Quantization (Snap Mode)
    # -----------------------------------------------------------------------

    def apply_grid_snap(self, pt: np.ndarray, origin: Optional[np.ndarray] = None) -> np.ndarray:
        """
        AutoCAD Snap Mode: Quantizes continuous cursor position to the nearest grid step:
        P' = P0 + round((P - P0) / S) * S
        """
        if not self.snap_enabled or self.snap_spacing <= 1e-5:
            return pt

        orig = origin if origin is not None else np.zeros(3, dtype=np.float32)
        s = self.snap_spacing
        quantized = orig + np.round((pt - orig) / s) * s
        return quantized.astype(np.float32)

    # -----------------------------------------------------------------------
    # 2. Direction Constraint (Ortho Mode)
    # -----------------------------------------------------------------------

    def apply_ortho(self, current_pt: np.ndarray, base_pt: Optional[np.ndarray]) -> np.ndarray:
        """
        AutoCAD Ortho Mode: Restricts motion to the primary orthogonal axes (X, Y, Z):
        Compares delta magnitudes and snaps to the dominant coordinate axis.
        """
        if not self.ortho_enabled or base_pt is None:
            return current_pt

        delta = current_pt - base_pt
        dx = abs(delta[0])
        dy = abs(delta[1])
        dz = abs(delta[2])

        result = base_pt.copy()
        if dx >= dy and dx >= dz:
            result[0] = current_pt[0]
        elif dy >= dx and dy >= dz:
            result[1] = current_pt[1]
        else:
            result[2] = current_pt[2]

        return result.astype(np.float32)

    # -----------------------------------------------------------------------
    # 3. Angular Constraint (Polar Tracking)
    # -----------------------------------------------------------------------

    def apply_polar(self, current_pt: np.ndarray, base_pt: Optional[np.ndarray]) -> Tuple[np.ndarray, Optional[PolarGuide]]:
        """
        AutoCAD Polar Tracking: Snaps cursor to angular increments:
        P' = P0 + r * (cos theta_snap, sin theta_snap)
        Returns the adjusted point and active PolarGuide ray.
        """
        if not self.polar_enabled or base_pt is None:
            self.active_polar = None
            return current_pt, None

        # Horizontal ground projection (X, Z) or 3D vector
        delta = current_pt - base_pt
        dist = float(np.linalg.norm(delta))
        if dist < 1e-4:
            self.active_polar = None
            return current_pt, None

        # Angle on the XZ workplane
        angle_rad = math.atan2(delta[2], delta[0])
        angle_deg = math.degrees(angle_rad) % 360.0

        inc = self.polar_increment_deg
        nearest_step = round(angle_deg / inc) * inc
        nearest_step %= 360.0

        diff = abs(angle_deg - nearest_step)
        if diff > 180.0:
            diff = 360.0 - diff

        if diff <= self.polar_tolerance_deg:
            snap_rad = math.radians(nearest_step)
            dir_vec = np.array([math.cos(snap_rad), 0.0, math.sin(snap_rad)], dtype=np.float32)
            # Projected point along the exact polar angle
            proj_dist = float(delta[0] * dir_vec[0] + delta[2] * dir_vec[2])
            snapped_pt = base_pt.copy()
            snapped_pt[0] = base_pt[0] + proj_dist * dir_vec[0]
            snapped_pt[2] = base_pt[2] + proj_dist * dir_vec[2]
            snapped_pt[1] = current_pt[1] # preserve Y

            guide = PolarGuide(
                is_active=True,
                base_pt=base_pt.copy(),
                direction=dir_vec,
                angle_deg=nearest_step,
                distance=abs(proj_dist)
            )
            self.active_polar = guide
            return snapped_pt, guide

        self.active_polar = None
        return current_pt, None

    # -----------------------------------------------------------------------
    # 4. Geometric Feature Extraction (Object Snap - OSNAP)
    # -----------------------------------------------------------------------

    def find_nearest_osnap(
        self,
        mouse_screen_xy: np.ndarray,
        objects: List[Any],
        project_to_screen_fn: Any,
        active_plane: Optional[Any] = None
    ) -> Optional[SnapResult]:
        """
        Searches all visible geometry for feature points within screen aperture radius d:
        d = sqrt((xc - xf)^2 + (yc - yf)^2) <= aperture_px
        Prioritizes feature points lying on active_plane if present.
        """
        if not self.osnap_enabled or not objects:
            self.active_snap = None
            return None

        aperture = self.osnap_aperture_px
        closest_snap: Optional[SnapResult] = None
        min_dist_px = aperture
        closest_is_on_plane = False

        def check_candidate(cand_type: SnapType, world_pt: np.ndarray, s_pt: np.ndarray, desc_prefix: str, obj_id: int):
            nonlocal min_dist_px, closest_snap, closest_is_on_plane
            d_px = float(np.linalg.norm(s_pt - mouse_screen_xy))
            if d_px > aperture:
                return

            is_on_plane = False
            if active_plane is not None and hasattr(active_plane, "normal") and hasattr(active_plane, "origin"):
                dist_to_plane = abs(float(np.dot(active_plane.normal, world_pt - active_plane.origin)))
                if dist_to_plane < 1e-2:
                    is_on_plane = True
                else:
                    # When a construction plane (UCS / DUCS) is active, do not snap to occluded back faces
                    return

            should_replace = False
            if closest_snap is None:
                should_replace = True
            elif is_on_plane and not closest_is_on_plane:
                # Priority: candidate on active construction plane beats candidate on back faces
                should_replace = True
            elif is_on_plane == closest_is_on_plane:
                if d_px < min_dist_px:
                    should_replace = True

            if should_replace:
                min_dist_px = d_px
                closest_is_on_plane = is_on_plane
                closest_snap = SnapResult(
                    snap_type=cand_type,
                    world_pos=world_pt.copy(),
                    screen_pos=s_pt,
                    dist_screen_px=d_px,
                    obj_id=obj_id,
                    description=f"{desc_prefix} ({world_pt[0]:.1f}, {world_pt[1]:.1f}, {world_pt[2]:.1f})"
                )

        for obj in objects:
            if not getattr(obj, "visible", True) or not hasattr(obj, "mesh"):
                continue

            verts = obj.mesh.vertices + obj.position
            edges = obj.mesh.edges + obj.position if len(obj.mesh.edges) > 0 else np.zeros((0, 2, 3), dtype=np.float32)
            bb_min, bb_max = obj.mesh.bounding_box
            center = (bb_min + bb_max) * 0.5 + obj.position

            # Fast broadphase screen rejection: skip only if object's bounding sphere is far from cursor
            s_center = project_to_screen_fn(center)
            if s_center is not None:
                diag = float(np.linalg.norm(bb_max - bb_min))
                s_corner = project_to_screen_fn(center + np.array([diag * 0.5, 0.0, 0.0], dtype=np.float32))
                s_radius = float(np.linalg.norm(s_corner - s_center)) * 1.5 + aperture if s_corner is not None else 600.0
                d_sq = float((s_center[0] - mouse_screen_xy[0]) ** 2 + (s_center[1] - mouse_screen_xy[1]) ** 2)
                if d_sq > (s_radius + aperture) ** 2:
                    continue

            # 1. Endpoints (Vertices) - sample large meshes to eliminate lag
            if self.osnap_modes.get(SnapType.ENDPOINT, True) and len(verts) > 0:
                v_subset = verts if len(verts) <= 120 else verts[::max(1, len(verts) // 80)]
                for v in v_subset:
                    s_pt = project_to_screen_fn(v)
                    if s_pt is not None:
                        check_candidate(SnapType.ENDPOINT, v, s_pt, "Endpoint", obj.obj_id)

            # 2. Midpoints (Edge centers) - sample dense wireframes
            if self.osnap_modes.get(SnapType.MIDPOINT, True) and len(edges) > 0:
                e_subset = edges if len(edges) <= 120 else edges[::max(1, len(edges) // 80)]
                for seg in e_subset:
                    mid = (seg[0] + seg[1]) * 0.5
                    s_pt = project_to_screen_fn(mid)
                    if s_pt is not None:
                        check_candidate(SnapType.MIDPOINT, mid, s_pt, "Midpoint", obj.obj_id)

            # 3. Center & Geometric Center
            if self.osnap_modes.get(SnapType.CENTER, True):
                s_center = project_to_screen_fn(center)
                if s_center is not None:
                    check_candidate(SnapType.CENTER, center, s_center, "Center", obj.obj_id)

            # 4. Nearest Point along Wireframe Edges (Geometric snaps take priority)
            if self.osnap_modes.get(SnapType.NEAREST, True) and len(edges) > 0 and (closest_snap is None or closest_snap.snap_type == SnapType.NEAREST):
                for seg in edges:
                    s0 = project_to_screen_fn(seg[0])
                    s1 = project_to_screen_fn(seg[1])
                    if s0 is not None and s1 is not None:
                        # Project mouse_screen_xy onto 2D segment s0 -> s1
                        v_seg = s1 - s0
                        l_sq = float(np.dot(v_seg, v_seg))
                        if l_sq > 1e-4:
                            t = float(np.dot(mouse_screen_xy - s0, v_seg)) / l_sq
                            t_clamped = max(0.05, min(0.95, t))
                            proj_screen = s0 + t_clamped * v_seg
                            nearest_world = seg[0] + t_clamped * (seg[1] - seg[0])
                            check_candidate(SnapType.NEAREST, nearest_world, proj_screen, "Nearest", obj.obj_id)

        self.active_snap = closest_snap
        return closest_snap

    # -----------------------------------------------------------------------
    # 5. Restrict Cursor Pipeline
    # -----------------------------------------------------------------------

    def constrain_cursor_position(
        self,
        raw_world_pt: np.ndarray,
        base_pt: Optional[np.ndarray] = None
    ) -> Tuple[np.ndarray, Optional[SnapResult], Optional[PolarGuide]]:
        """
        Coordinates the complete cursor constraint pipeline:
        1. If geometric OSNAP is acquired -> OSNAP takes absolute priority!
        2. Else if Polar Tracking is active -> snaps to Polar ray
        3. Else if Ortho Mode is active -> restricts to dominant orthogonal axis
        4. Else if Snap Mode is active -> quantizes to coordinate grid
        """
        # 1. OSNAP Priority
        if self.active_snap is not None:
            return self.active_snap.world_pos.copy(), self.active_snap, None

        pt = raw_world_pt.copy()

        # 2. Polar Tracking
        if self.polar_enabled and base_pt is not None:
            pt, polar_guide = self.apply_polar(pt, base_pt)
            if polar_guide is not None:
                return pt, None, polar_guide

        # 3. Ortho Mode
        if self.ortho_enabled and base_pt is not None:
            pt = self.apply_ortho(pt, base_pt)
            return pt, None, None

        # 4. Snap Mode
        if self.snap_enabled:
            pt = self.apply_grid_snap(pt, origin=base_pt)

        return pt, None, None
