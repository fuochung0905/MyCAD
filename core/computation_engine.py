# -*- coding: utf-8 -*-
"""
MyCAD Computation Engine
Centralizes all high-performance mathematical, geometric, spatial, selection,
and mesh computation algorithms.

Strictly decoupled from UI (Qt, PySide6, widgets, and user events).
Configurable to execute on:
  1. C++ Native Engine (MSVC /O2 AVX2 cad_core.dll) - Maximum Speed
  2. Pure Python / NumPy Fallback Engine           - 100% Portable
"""

from __future__ import annotations
import math
from typing import Optional, Tuple, List, Dict, Any
import numpy as np

try:
    from .cpp_bridge import (
        is_cpp_active, set_cpp_enabled, get_cpp_status,
        cpp_generate_box, cpp_generate_cylinder, cpp_generate_sphere,
        cpp_calculate_normals, cpp_raycast_mesh,
        cpp_test_window_selection, cpp_test_crossing_selection,
        cpp_cluster_mesh, cpp_batch_translate, cpp_batch_rotate, cpp_batch_scale,
    )
except (ImportError, ValueError):
    from core.cpp_bridge import (
        is_cpp_active, set_cpp_enabled, get_cpp_status,
        cpp_generate_box, cpp_generate_cylinder, cpp_generate_sphere,
        cpp_calculate_normals, cpp_raycast_mesh,
        cpp_test_window_selection, cpp_test_crossing_selection,
        cpp_cluster_mesh, cpp_batch_translate, cpp_batch_rotate, cpp_batch_scale,
    )


def _get_mesh_data_cls():
    try:
        from core.geometry import MeshData
    except (ImportError, ValueError):
        from core.geometry import MeshData
    return MeshData


class ComputationEngine:
    """
    Unified CAD Computation Engine providing high-speed geometric algorithms
    with seamless switching between C++ Core and Python fallback.
    """

    @classmethod
    def get_status(cls) -> Dict[str, Any]:
        """Returns the active backend and capability details."""
        return get_cpp_status()

    @classmethod
    def set_backend(cls, backend: str) -> str:
        """
        Switches calculation engine.
        Accepts: 'cpp' / 'c++' / 'native' or 'python' / 'py'.
        Returns the resulting active backend description.
        """
        b = backend.lower().strip()
        if b in ("cpp", "c++", "native", "fast"):
            set_cpp_enabled(True)
        elif b in ("python", "py", "fallback", "safe"):
            set_cpp_enabled(False)
        else:
            raise ValueError(f"Unknown computation backend '{backend}'. Choose 'cpp' or 'python'.")

        status = cls.get_status()
        return status["backend"]

    @classmethod
    def is_cpp_active(cls) -> bool:
        return is_cpp_active()

    # -----------------------------------------------------------------------
    # Primitive Geometry Generation
    # -----------------------------------------------------------------------

    @classmethod
    def generate_box(cls, dx: float, dy: float, dz: float) -> Any:
        """Generates a rectangular box mesh with sharp edges and normals."""
        MeshData = _get_mesh_data_cls()
        if cls.is_cpp_active():
            res = cpp_generate_box(dx, dy, dz)
            if res is not None:
                verts, norms, tris, edges = res
                return MeshData(vertices=verts, normals=norms, triangles=tris, edges=edges)

        # Python / NumPy fallback
        return cls._python_generate_box(dx, dy, dz)

    @classmethod
    def generate_cylinder(cls, radius: float, height: float, segments: int = 36) -> Any:
        """Generates a cylinder mesh with smooth side walls and circular rim edges."""
        MeshData = _get_mesh_data_cls()
        if cls.is_cpp_active():
            res = cpp_generate_cylinder(radius, height, segments)
            if res is not None:
                verts, norms, tris, edges = res
                return MeshData(vertices=verts, normals=norms, triangles=tris, edges=edges)

        # Python / NumPy fallback
        return cls._python_generate_cylinder(radius, height, segments)

    @classmethod
    def generate_sphere(cls, radius: float, rings: int = 18, sectors: int = 36) -> Any:
        """Generates a UV sphere mesh with smooth normals and equator wireframe."""
        MeshData = _get_mesh_data_cls()
        if cls.is_cpp_active():
            res = cpp_generate_sphere(radius, rings, sectors)
            if res is not None:
                verts, norms, tris, edges = res
                return MeshData(vertices=verts, normals=norms, triangles=tris, edges=edges)

        # Python / NumPy fallback
        return cls._python_generate_sphere(radius, rings, sectors)

    # -----------------------------------------------------------------------
    # Spatial Raycasting & Picking
    # -----------------------------------------------------------------------

    @classmethod
    def raycast_mesh(cls, ray_origin: np.ndarray, ray_dir: np.ndarray,
                     obj_pos: np.ndarray, verts: np.ndarray, tris: np.ndarray,
                     cached_aabb: Optional[Tuple[np.ndarray, np.ndarray]] = None) -> Dict[str, Any]:
        """
        Performs Möller-Trumbore ray-mesh intersection.
        Returns dict with keys: 'hit' (bool), 't' (float), 'face_index' (int), 'hit_point' (ndarray), 'normal' (ndarray).
        """
        if cls.is_cpp_active():
            res = cpp_raycast_mesh(ray_origin, ray_dir, obj_pos, verts, tris, cached_aabb)
            if res is not None:
                return res

        # Python fallback
        return cls._python_raycast_mesh(ray_origin, ray_dir, obj_pos, verts, tris, cached_aabb)

    # -----------------------------------------------------------------------
    # 2D Selection Algorithms (Window & Crossing)
    # -----------------------------------------------------------------------

    @classmethod
    def test_window_selection(cls, screen_pts_xy: np.ndarray,
                              rect_left: float, rect_top: float,
                              rect_right: float, rect_bottom: float) -> bool:
        """Window Selection (Blue): Returns True if ALL projected points are strictly enclosed."""
        if len(screen_pts_xy) == 0:
            return False

        if cls.is_cpp_active():
            res = cpp_test_window_selection(screen_pts_xy, rect_left, rect_top, rect_right, rect_bottom)
            if res is not None:
                return res

        rx0 = min(rect_left, rect_right)
        rx1 = max(rect_left, rect_right)
        ry0 = min(rect_top, rect_bottom)
        ry1 = max(rect_top, rect_bottom)

        x = screen_pts_xy[:, 0]
        y = screen_pts_xy[:, 1]
        return bool(np.all((x >= rx0) & (x <= rx1) & (y >= ry0) & (y <= ry1)))

    @classmethod
    def test_crossing_selection(cls, screen_pts_xy: np.ndarray,
                                edges: Optional[np.ndarray],
                                rect_left: float, rect_top: float,
                                rect_right: float, rect_bottom: float) -> bool:
        """Crossing Selection (Green): Returns True if ANY point is enclosed OR any boundary intersects."""
        if len(screen_pts_xy) == 0:
            return False

        if cls.is_cpp_active():
            res = cpp_test_crossing_selection(screen_pts_xy, edges, rect_left, rect_top, rect_right, rect_bottom)
            if res is not None:
                return res

        rx0 = min(rect_left, rect_right)
        rx1 = max(rect_left, rect_right)
        ry0 = min(rect_top, rect_bottom)
        ry1 = max(rect_top, rect_bottom)

        x = screen_pts_xy[:, 0]
        y = screen_pts_xy[:, 1]

        # 1. Any point inside
        if np.any((x >= rx0) & (x <= rx1) & (y >= ry0) & (y <= ry1)):
            return True

        # 2. Overlap of bounding rectangles
        min_px, max_px = float(x.min()), float(x.max())
        min_py, max_py = float(y.min()), float(y.max())
        if max_px < rx0 or min_px > rx1 or max_py < ry0 or min_py > ry1:
            return False

        return True

    # -----------------------------------------------------------------------
    # Mesh Decimation / 3D Voxel Clustering (LOD)
    # -----------------------------------------------------------------------

    @classmethod
    def cluster_mesh(cls, verts: np.ndarray, tris: np.ndarray, grid_size: float) -> Any:
        """Decimates mesh vertices into 3D voxel cells."""
        MeshData = _get_mesh_data_cls()
        if cls.is_cpp_active():
            res = cpp_cluster_mesh(verts, tris, grid_size)
            if res is not None:
                out_verts, out_norms, out_tris, out_edges = res
                return MeshData(vertices=out_verts, normals=out_norms, triangles=out_tris, edges=out_edges)

        # Python / NumPy fallback
        return cls._python_cluster_mesh(verts, tris, grid_size)

    # -----------------------------------------------------------------------
    # Batch Transformations
    # -----------------------------------------------------------------------

    @classmethod
    def batch_translate(cls, verts: np.ndarray, dx: float, dy: float, dz: float):
        """Translates vertices in-place."""
        if cls.is_cpp_active():
            if cpp_batch_translate(verts, dx, dy, dz):
                return
        verts[:, 0] += dx
        verts[:, 1] += dy
        verts[:, 2] += dz

    @classmethod
    def batch_rotate(cls, verts: np.ndarray, pivot: np.ndarray, axis: np.ndarray, angle_rad: float):
        """Rotates vertices around arbitrary 3D axis in-place."""
        if cls.is_cpp_active():
            if cpp_batch_rotate(verts, pivot, axis, angle_rad):
                return

        # Python fallback via Rodrigues' formula
        k = axis / (np.linalg.norm(axis) + 1e-7)
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)
        v = verts - pivot
        cross_kv = np.cross(k, v)
        dot_kv = np.sum(v * k, axis=1, keepdims=True)
        v_rot = v * cos_a + cross_kv * sin_a + k * dot_kv * (1.0 - cos_a)
        verts[:] = v_rot + pivot

    @classmethod
    def batch_scale(cls, verts: np.ndarray, pivot: np.ndarray, sx: float, sy: float, sz: float):
        """Scales vertices about pivot point in-place."""
        if cls.is_cpp_active():
            if cpp_batch_scale(verts, pivot, sx, sy, sz):
                return
        verts[:, 0] = pivot[0] + (verts[:, 0] - pivot[0]) * sx
        verts[:, 1] = pivot[1] + (verts[:, 1] - pivot[1]) * sy
        verts[:, 2] = pivot[2] + (verts[:, 2] - pivot[2]) * sz

    @classmethod
    def batch_mirror(cls, verts: np.ndarray, plane_pt: np.ndarray, plane_normal: np.ndarray):
        """Mirrors vertices across an arbitrary 3D plane in-place."""
        n = plane_normal / (np.linalg.norm(plane_normal) + 1e-7)
        v = verts - plane_pt
        dist = np.sum(v * n, axis=1, keepdims=True)
        verts[:] = verts - 2.0 * dist * n

    # -----------------------------------------------------------------------
    # Internal Python Fallbacks
    # -----------------------------------------------------------------------

    @staticmethod
    def _python_generate_box(dx: float, dy: float, dz: float) -> Any:
        MeshData = _get_mesh_data_cls()
        x0, x1 = -dx / 2.0, dx / 2.0
        y0, y1 = -dy / 2.0, dy / 2.0
        z0, z1 = -dz / 2.0, dz / 2.0

        raw_verts = []
        raw_normals = []
        raw_tris = []

        faces = [
            ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0.0, 0.0, 1.0)),
            ([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], (0.0, 0.0, -1.0)),
            ([(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)], (0.0, 1.0, 0.0)),
            ([(x0, y0, z1), (x0, y0, z0), (x1, y0, z0), (x1, y0, z1)], (0.0, -1.0, 0.0)),
            ([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], (1.0, 0.0, 0.0)),
            ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (-1.0, 0.0, 0.0)),
        ]

        vert_offset = 0
        for quad_pts, norm in faces:
            for pt in quad_pts:
                raw_verts.append(pt)
                raw_normals.append(norm)
            raw_tris.append([vert_offset, vert_offset + 1, vert_offset + 2])
            raw_tris.append([vert_offset, vert_offset + 2, vert_offset + 3])
            vert_offset += 4

        c = [
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)
        ]
        edges_idx = [
            (0,1), (1,2), (2,3), (3,0),
            (4,5), (5,6), (6,7), (7,4),
            (0,4), (1,5), (2,6), (3,7)
        ]
        edges = np.array([[c[i], c[j]] for i, j in edges_idx], dtype=np.float32)

        return MeshData(
            vertices=np.array(raw_verts, dtype=np.float32),
            normals=np.array(raw_normals, dtype=np.float32),
            triangles=np.array(raw_tris, dtype=np.int32),
            edges=edges
        )

    @staticmethod
    def _python_generate_cylinder(radius: float, height: float, segments: int = 36) -> Any:
        MeshData = _get_mesh_data_cls()
        y0, y1 = -height / 2.0, height / 2.0
        raw_verts = []
        raw_normals = []
        raw_tris = []
        top_rim, bot_rim = [], []

        angles = [2.0 * math.pi * i / segments for i in range(segments)]
        for a in angles:
            nx, nz = math.cos(a), math.sin(a)
            top_rim.append((radius * nx, y1, radius * nz))
            bot_rim.append((radius * nx, y0, radius * nz))

        for i in range(segments):
            next_i = (i + 1) % segments
            a0, a1 = angles[i], angles[next_i]
            n0x, n0z = math.cos(a0), math.sin(a0)
            n1x, n1z = math.cos(a1), math.sin(a1)
            p0 = (radius * n0x, y0, radius * n0z)
            p1 = (radius * n1x, y0, radius * n1z)
            p2 = (radius * n1x, y1, radius * n1z)
            p3 = (radius * n0x, y1, radius * n0z)

            idx = len(raw_verts)
            raw_verts.extend([p0, p1, p2, p3])
            raw_normals.extend([(n0x, 0.0, n0z), (n1x, 0.0, n1z), (n1x, 0.0, n1z), (n0x, 0.0, n0z)])
            raw_tris.append([idx, idx + 1, idx + 2])
            raw_tris.append([idx, idx + 2, idx + 3])

        top_center = len(raw_verts)
        raw_verts.append((0.0, y1, 0.0))
        raw_normals.append((0.0, 1.0, 0.0))
        cap_top = len(raw_verts)
        for p in top_rim:
            raw_verts.append(p)
            raw_normals.append((0.0, 1.0, 0.0))
        for i in range(segments):
            raw_tris.append([top_center, cap_top + i, cap_top + ((i + 1) % segments)])

        bot_center = len(raw_verts)
        raw_verts.append((0.0, y0, 0.0))
        raw_normals.append((0.0, -1.0, 0.0))
        cap_bot = len(raw_verts)
        for p in bot_rim:
            raw_verts.append(p)
            raw_normals.append((0.0, -1.0, 0.0))
        for i in range(segments):
            raw_tris.append([bot_center, cap_bot + ((i + 1) % segments), cap_bot + i])

        edges_list = []
        for i in range(segments):
            next_i = (i + 1) % segments
            edges_list.append([top_rim[i], top_rim[next_i]])
            edges_list.append([bot_rim[i], bot_rim[next_i]])
        for i in (0, segments // 4, segments // 2, 3 * segments // 4):
            edges_list.append([bot_rim[i], top_rim[i]])

        return MeshData(
            vertices=np.array(raw_verts, dtype=np.float32),
            normals=np.array(raw_normals, dtype=np.float32),
            triangles=np.array(raw_tris, dtype=np.int32),
            edges=np.array(edges_list, dtype=np.float32)
        )

    @staticmethod
    def _python_generate_sphere(radius: float, lat_segments: int = 18, lon_segments: int = 36) -> Any:
        MeshData = _get_mesh_data_cls()
        raw_verts = []
        raw_normals = []
        raw_tris = []

        for i in range(lat_segments + 1):
            v = i / lat_segments
            phi = v * math.pi
            sin_phi = math.sin(phi)
            cos_phi = math.cos(phi)

            for j in range(lon_segments + 1):
                u = j / lon_segments
                theta = u * 2.0 * math.pi
                sin_theta = math.sin(theta)
                cos_theta = math.cos(theta)

                nx = sin_phi * cos_theta
                ny = sin_phi * sin_theta
                nz = cos_phi

                raw_verts.append((radius * nx, radius * ny, radius * nz))
                raw_normals.append((nx, ny, nz))

        stride = lon_segments + 1
        for i in range(lat_segments):
            for j in range(lon_segments):
                p1 = i * stride + j
                p2 = p1 + stride
                raw_tris.append([p1, p2, p1 + 1])
                raw_tris.append([p1 + 1, p2, p2 + 1])

        equator_edges = []
        eq_pts = []
        for j in range(lon_segments):
            theta = (j / lon_segments) * 2.0 * math.pi
            eq_pts.append((radius * math.cos(theta), radius * math.sin(theta), 0.0))
        for j in range(lon_segments):
            equator_edges.append([eq_pts[j], eq_pts[(j + 1) % lon_segments]])

        return MeshData(
            vertices=np.array(raw_verts, dtype=np.float32),
            normals=np.array(raw_normals, dtype=np.float32),
            triangles=np.array(raw_tris, dtype=np.int32),
            edges=np.array(equator_edges, dtype=np.float32)
        )

    @staticmethod
    def _python_raycast_mesh(ray_origin: np.ndarray, ray_dir: np.ndarray,
                            obj_pos: np.ndarray, verts: np.ndarray, tris: np.ndarray,
                            cached_aabb: Optional[Tuple[np.ndarray, np.ndarray]]) -> Dict[str, Any]:
        hit_dist = float("inf")
        hit_tri = -1
        local_origin = ray_origin - obj_pos
        hit_norm = np.zeros(3, dtype=np.float32)

        for idx, tri in enumerate(tris):
            v0, v1, v2 = verts[tri[0]], verts[tri[1]], verts[tri[2]]
            e1 = v1 - v0
            e2 = v2 - v0
            h = np.cross(ray_dir, e2)
            a = float(np.dot(e1, h))
            if abs(a) < 1e-7:
                continue
            f = 1.0 / a
            s = local_origin - v0
            u = f * float(np.dot(s, h))
            if u < 0.0 or u > 1.0:
                continue
            q = np.cross(s, e1)
            v = f * float(np.dot(ray_dir, q))
            if v < 0.0 or (u + v) > 1.0:
                continue
            t = f * float(np.dot(e2, q))
            if 1e-4 < t < hit_dist:
                hit_dist = t
                hit_tri = idx
                fn = np.cross(e1, e2)
                l = np.linalg.norm(fn)
                hit_norm = (fn / (l + 1e-7)).astype(np.float32)

        if hit_tri >= 0:
            return {
                "hit": True,
                "t": hit_dist,
                "face_index": hit_tri,
                "hit_point": (ray_origin + hit_dist * ray_dir).astype(np.float32),
                "normal": hit_norm,
            }
        return {"hit": False, "t": float("inf"), "face_index": -1}

    @staticmethod
    def _python_cluster_mesh(verts: np.ndarray, triangles: np.ndarray, grid_size: float) -> Any:
        MeshData = _get_mesh_data_cls()
        if len(verts) < 12 or len(triangles) < 4:
            return MeshData(verts, np.zeros_like(verts), triangles, np.zeros((0, 2, 3), dtype=np.float32))

        bb_min = verts.min(axis=0)
        cell_coords = np.floor((verts - bb_min) / grid_size).astype(np.int64)
        flat_keys = (cell_coords[:, 0] & 0x1FFFFF) | ((cell_coords[:, 1] & 0x1FFFFF) << 21) | ((cell_coords[:, 2] & 0x1FFFFF) << 42)

        unique_keys, inverse_indices = np.unique(flat_keys, return_inverse=True)
        num_clusters = len(unique_keys)
        counts = np.bincount(inverse_indices, minlength=num_clusters).astype(np.float32)
        counts = np.where(counts > 0, counts, 1.0)
        cx = np.bincount(inverse_indices, weights=verts[:, 0], minlength=num_clusters) / counts
        cy = np.bincount(inverse_indices, weights=verts[:, 1], minlength=num_clusters) / counts
        cz = np.bincount(inverse_indices, weights=verts[:, 2], minlength=num_clusters) / counts
        new_verts = np.column_stack([cx, cy, cz]).astype(np.float32)

        new_tris = inverse_indices[triangles]
        valid = (new_tris[:, 0] != new_tris[:, 1]) & (new_tris[:, 1] != new_tris[:, 2]) & (new_tris[:, 2] != new_tris[:, 0])
        new_tris = np.ascontiguousarray(new_tris[valid], dtype=np.int32)

        return MeshData(
            vertices=new_verts,
            normals=np.zeros_like(new_verts),
            triangles=new_tris,
            edges=np.zeros((0, 2, 3), dtype=np.float32)
        )
