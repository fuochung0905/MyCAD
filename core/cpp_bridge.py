# -*- coding: utf-8 -*-
"""
MyCAD C++ Core Engine Bridge
Provides zero-copy, high-performance ctypes bindings between Python/Qt and the
native C++ cad_core.dll computation engine.

When active, high-load geometric calculations, Möller-Trumbore raycasting,
spatial selection tests, 3D voxel clustering (LOD), and entity transformations
are computed in optimized C++ (MSVC /O2, SIMD/AVX).
A pure Python/NumPy fallback is seamlessly maintained.
"""

from __future__ import annotations
import ctypes
import os
import sys
from pathlib import Path
from typing import Optional, Tuple
import numpy as np

# ---------------------------------------------------------------------------
# C-ABI Data Structures matching include/cad_types.h (#pragma pack(push, 1))
# ---------------------------------------------------------------------------

class C_Vec3(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("x", ctypes.c_float),
        ("y", ctypes.c_float),
        ("z", ctypes.c_float),
    ]

    def to_numpy(self) -> np.ndarray:
        return np.array([self.x, self.y, self.z], dtype=np.float32)

    @classmethod
    def from_numpy(cls, arr: np.ndarray) -> C_Vec3:
        return cls(float(arr[0]), float(arr[1]), float(arr[2]))


class C_AABB(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("min_pt", C_Vec3),
        ("max_pt", C_Vec3),
        ("center", C_Vec3),
        ("size", C_Vec3),
        ("radius", ctypes.c_float),
    ]


class C_Ray3D(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("origin", C_Vec3),
        ("direction", C_Vec3),
    ]


class C_HitResult(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("hit", ctypes.c_int32),
        ("t", ctypes.c_float),
        ("face_index", ctypes.c_int32),
        ("hit_point", C_Vec3),
        ("normal", C_Vec3),
    ]


class C_EdgeIndices(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("v0", ctypes.c_int32),
        ("v1", ctypes.c_int32),
    ]


class C_TriIndices(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("v0", ctypes.c_int32),
        ("v1", ctypes.c_int32),
        ("v2", ctypes.c_int32),
    ]


# --- LibreCAD C-API Structs ---

class CadSnapFlags:
    SNAP_NONE          = 0
    SNAP_ENDPOINT      = 1 << 0
    SNAP_MIDPOINT      = 1 << 1
    SNAP_CENTER        = 1 << 2
    SNAP_INTERSECTION  = 1 << 3
    SNAP_PERPENDICULAR = 1 << 4
    SNAP_QUADRANT      = 1 << 5
    SNAP_NEAREST       = 1 << 6
    SNAP_ALL           = 0x7F


class C_CadSnapResult(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("snapped", ctypes.c_int32),
        ("snap_type", ctypes.c_uint32),
        ("snap_point", C_Vec3),
        ("distance_sq", ctypes.c_float),
        ("entity_id", ctypes.c_int32),
    ]


class C_LineSegment3D(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("p1", C_Vec3),
        ("p2", C_Vec3),
        ("entity_id", ctypes.c_int32),
    ]


class C_CircleData3D(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("center", C_Vec3),
        ("radius", ctypes.c_float),
        ("normal", C_Vec3),
        ("entity_id", ctypes.c_int32),
    ]


class C_FilletResult(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("success", ctypes.c_int32),
        ("arc_center", C_Vec3),
        ("radius", ctypes.c_float),
        ("tangent_pt1", C_Vec3),
        ("tangent_pt2", C_Vec3),
        ("start_angle_deg", ctypes.c_float),
        ("end_angle_deg", ctypes.c_float),
    ]


class C_ChamferResult(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("success", ctypes.c_int32),
        ("chamfer_pt1", C_Vec3),
        ("chamfer_pt2", C_Vec3),
    ]


# ---------------------------------------------------------------------------
# DLL Loader & Function Binding
# ---------------------------------------------------------------------------

_DLL_HANDLE: Optional[ctypes.CDLL] = None
_CPP_AVAILABLE: bool = False
_CPP_ENABLED: bool = True  # User configuration toggle
_CPP_ERROR_MSG: str = ""


def _find_dll_path() -> Optional[Path]:
    """Locates the compiled cad_core dynamic library (.dll on Windows, .so on Linux)."""
    current_dir = Path(__file__).resolve().parent
    lib_names = ["cad_core.dll", "libcad_core.so", "cad_core.so"]
    search_dirs = [
        current_dir.parent / "cpp_core" / "bin",
        current_dir,
        current_dir.parent,
    ]
    for d in search_dirs:
        for name in lib_names:
            candidate = d / name
            if candidate.is_file():
                return candidate
    return None


def init_cpp_core() -> bool:
    """Initializes the C++ Core DLL and binds exports."""
    global _DLL_HANDLE, _CPP_AVAILABLE

    dll_path = _find_dll_path()
    if not dll_path:
        _CPP_AVAILABLE = False
        return False

    try:
        dll = ctypes.CDLL(str(dll_path))

        # Version
        dll.cad_core_get_version.restype = ctypes.c_char_p
        dll.cad_core_get_version.argtypes = []

        # Box Generation
        dll.cad_core_generate_box.restype = ctypes.c_int32
        dll.cad_core_generate_box.argtypes = [
            ctypes.c_float, ctypes.c_float, ctypes.c_float,
            ctypes.POINTER(ctypes.POINTER(C_Vec3)), ctypes.POINTER(ctypes.c_int32),
            ctypes.POINTER(ctypes.POINTER(C_Vec3)),
            ctypes.POINTER(ctypes.POINTER(C_TriIndices)), ctypes.POINTER(ctypes.c_int32),
            ctypes.POINTER(ctypes.POINTER(C_EdgeIndices)), ctypes.POINTER(ctypes.c_int32),
            ctypes.POINTER(C_AABB),
        ]

        # Cylinder Generation
        dll.cad_core_generate_cylinder.restype = ctypes.c_int32
        dll.cad_core_generate_cylinder.argtypes = [
            ctypes.c_float, ctypes.c_float, ctypes.c_int32,
            ctypes.POINTER(ctypes.POINTER(C_Vec3)), ctypes.POINTER(ctypes.c_int32),
            ctypes.POINTER(ctypes.POINTER(C_Vec3)),
            ctypes.POINTER(ctypes.POINTER(C_TriIndices)), ctypes.POINTER(ctypes.c_int32),
            ctypes.POINTER(ctypes.POINTER(C_EdgeIndices)), ctypes.POINTER(ctypes.c_int32),
            ctypes.POINTER(C_AABB),
        ]

        # Sphere Generation
        dll.cad_core_generate_sphere.restype = ctypes.c_int32
        dll.cad_core_generate_sphere.argtypes = [
            ctypes.c_float, ctypes.c_int32, ctypes.c_int32,
            ctypes.POINTER(ctypes.POINTER(C_Vec3)), ctypes.POINTER(ctypes.c_int32),
            ctypes.POINTER(ctypes.POINTER(C_Vec3)),
            ctypes.POINTER(ctypes.POINTER(C_TriIndices)), ctypes.POINTER(ctypes.c_int32),
            ctypes.POINTER(ctypes.POINTER(C_EdgeIndices)), ctypes.POINTER(ctypes.c_int32),
            ctypes.POINTER(C_AABB),
        ]

        # Normals Calculation
        dll.cad_core_calculate_normals.restype = None
        dll.cad_core_calculate_normals.argtypes = [
            ctypes.c_void_p, ctypes.c_int32,
            ctypes.c_void_p, ctypes.c_int32,
            ctypes.c_void_p,
        ]

        # AABB Calculation
        dll.cad_core_compute_aabb.restype = None
        dll.cad_core_compute_aabb.argtypes = [
            ctypes.c_void_p, ctypes.c_int32,
            ctypes.POINTER(C_Vec3),
            ctypes.POINTER(C_AABB),
        ]

        # Raycast Mesh
        dll.cad_core_raycast_mesh.restype = ctypes.c_int32
        dll.cad_core_raycast_mesh.argtypes = [
            ctypes.POINTER(C_Ray3D),
            ctypes.POINTER(C_Vec3),
            ctypes.c_void_p, ctypes.c_int32,
            ctypes.c_void_p, ctypes.c_int32,
            ctypes.POINTER(C_AABB),
            ctypes.POINTER(C_HitResult),
        ]

        # Accumulate Scene Extents
        dll.cad_core_accumulate_extents.restype = None
        dll.cad_core_accumulate_extents.argtypes = [
            ctypes.c_void_p, ctypes.c_int32,
            ctypes.POINTER(C_AABB),
        ]

        # Window Selection Test
        dll.cad_core_test_window_selection.restype = ctypes.c_int32
        dll.cad_core_test_window_selection.argtypes = [
            ctypes.c_void_p, ctypes.c_int32,
            ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
        ]

        # Crossing Selection Test
        dll.cad_core_test_crossing_selection.restype = ctypes.c_int32
        dll.cad_core_test_crossing_selection.argtypes = [
            ctypes.c_void_p, ctypes.c_int32,
            ctypes.c_void_p, ctypes.c_int32,
            ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
        ]

        # LOD Cluster Mesh
        dll.cad_core_cluster_mesh.restype = ctypes.c_int32
        dll.cad_core_cluster_mesh.argtypes = [
            ctypes.c_void_p, ctypes.c_int32,
            ctypes.c_void_p, ctypes.c_int32,
            ctypes.c_float,
            ctypes.POINTER(ctypes.POINTER(C_Vec3)), ctypes.POINTER(ctypes.c_int32),
            ctypes.POINTER(ctypes.POINTER(C_Vec3)),
            ctypes.POINTER(ctypes.POINTER(C_TriIndices)), ctypes.POINTER(ctypes.c_int32),
            ctypes.POINTER(ctypes.POINTER(C_EdgeIndices)), ctypes.POINTER(ctypes.c_int32),
        ]

        # Batch Transformations
        dll.cad_core_batch_translate.restype = None
        dll.cad_core_batch_translate.argtypes = [
            ctypes.c_void_p, ctypes.c_int32,
            ctypes.c_float, ctypes.c_float, ctypes.c_float,
        ]

        dll.cad_core_batch_rotate.restype = None
        dll.cad_core_batch_rotate.argtypes = [
            ctypes.c_void_p, ctypes.c_int32,
            ctypes.POINTER(C_Vec3), ctypes.POINTER(C_Vec3), ctypes.c_float,
        ]

        dll.cad_core_batch_scale.restype = None
        dll.cad_core_batch_scale.argtypes = [
            ctypes.c_void_p, ctypes.c_int32,
            ctypes.POINTER(C_Vec3), ctypes.c_float, ctypes.c_float, ctypes.c_float,
        ]

        # Memory Cleanup
        dll.cad_core_free_buffer.restype = None
        dll.cad_core_free_buffer.argtypes = [ctypes.c_void_p]

        # --- LibreCAD Geometry Math & Snap Bindings ---
        dll.cad_math_intersect_line_line.restype = ctypes.c_int32
        dll.cad_math_intersect_line_line.argtypes = [
            ctypes.POINTER(C_Vec3), ctypes.POINTER(C_Vec3),
            ctypes.POINTER(C_Vec3), ctypes.POINTER(C_Vec3),
            ctypes.c_int32, ctypes.POINTER(C_Vec3), ctypes.c_float,
        ]

        dll.cad_math_intersect_line_circle.restype = ctypes.c_int32
        dll.cad_math_intersect_line_circle.argtypes = [
            ctypes.POINTER(C_Vec3), ctypes.POINTER(C_Vec3),
            ctypes.POINTER(C_Vec3), ctypes.c_float,
            ctypes.c_int32, ctypes.POINTER(C_Vec3), ctypes.POINTER(C_Vec3), ctypes.c_float,
        ]

        dll.cad_math_intersect_circle_circle.restype = ctypes.c_int32
        dll.cad_math_intersect_circle_circle.argtypes = [
            ctypes.POINTER(C_Vec3), ctypes.c_float,
            ctypes.POINTER(C_Vec3), ctypes.c_float,
            ctypes.POINTER(C_Vec3), ctypes.POINTER(C_Vec3), ctypes.c_float,
        ]

        dll.cad_math_nearest_point_on_line.restype = None
        dll.cad_math_nearest_point_on_line.argtypes = [
            ctypes.POINTER(C_Vec3), ctypes.POINTER(C_Vec3), ctypes.POINTER(C_Vec3),
            ctypes.c_int32, ctypes.POINTER(C_Vec3), ctypes.POINTER(ctypes.c_float),
        ]

        dll.cad_math_calculate_fillet.restype = ctypes.c_int32
        dll.cad_math_calculate_fillet.argtypes = [
            ctypes.POINTER(C_Vec3), ctypes.POINTER(C_Vec3),
            ctypes.POINTER(C_Vec3), ctypes.POINTER(C_Vec3),
            ctypes.c_float, ctypes.POINTER(C_FilletResult),
        ]

        dll.cad_math_calculate_chamfer.restype = ctypes.c_int32
        dll.cad_math_calculate_chamfer.argtypes = [
            ctypes.POINTER(C_Vec3), ctypes.POINTER(C_Vec3),
            ctypes.POINTER(C_Vec3), ctypes.POINTER(C_Vec3),
            ctypes.c_float, ctypes.c_float, ctypes.POINTER(C_ChamferResult),
        ]

        dll.cad_math_eval_expression.restype = ctypes.c_double
        dll.cad_math_eval_expression.argtypes = [
            ctypes.c_char_p, ctypes.POINTER(ctypes.c_int32),
        ]

        dll.cad_snap_find_best_snap.restype = ctypes.c_int32
        dll.cad_snap_find_best_snap.argtypes = [
            ctypes.POINTER(C_Vec3), ctypes.c_float, ctypes.c_uint32,
            ctypes.POINTER(C_LineSegment3D), ctypes.c_int32,
            ctypes.POINTER(C_CircleData3D), ctypes.c_int32,
            ctypes.POINTER(C_Vec3), ctypes.POINTER(C_CadSnapResult),
        ]

        _DLL_HANDLE = dll
        _CPP_AVAILABLE = True
        _CPP_ERROR_MSG = ""
        return True
    except Exception as exc:
        _DLL_HANDLE = None
        _CPP_AVAILABLE = False
        _CPP_ERROR_MSG = str(exc)
        return False


# Auto-initialize on import
init_cpp_core()


# ---------------------------------------------------------------------------
# Configuration & Status
# ---------------------------------------------------------------------------

def is_cpp_available() -> bool:
    """Returns True if cad_core.dll was successfully loaded."""
    return _CPP_AVAILABLE


def is_cpp_active() -> bool:
    """Returns True if C++ engine is available AND enabled by configuration."""
    return _CPP_AVAILABLE and _CPP_ENABLED


def set_cpp_enabled(enabled: bool) -> bool:
    """Configures runtime usage of C++ core vs Python fallback."""
    global _CPP_ENABLED
    _CPP_ENABLED = bool(enabled)
    return is_cpp_active()


def get_cpp_status() -> dict:
    """Returns current configuration and operational status."""
    version = ""
    dll_path = ""
    if _CPP_AVAILABLE and _DLL_HANDLE:
        try:
            version = _DLL_HANDLE.cad_core_get_version().decode("utf-8")
        except Exception:
            version = "cad_core.dll (loaded)"
        p = _find_dll_path()
        dll_path = str(p) if p else "unknown"

    return {
        "available": _CPP_AVAILABLE,
        "enabled": _CPP_ENABLED,
        "active": is_cpp_active(),
        "version": version,
        "dll_path": dll_path,
        "error": _CPP_ERROR_MSG,
        "backend": "C++ Native Core (MSVC /O2)" if is_cpp_active() else "Pure Python / NumPy Core",
    }


# ---------------------------------------------------------------------------
# High-Level Pythonic C++ Wrappers
# ---------------------------------------------------------------------------

def cpp_generate_box(dx: float, dy: float, dz: float) -> Optional[Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    """Generates box mesh via C++ Core."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return None

    p_verts = ctypes.POINTER(C_Vec3)()
    p_norms = ctypes.POINTER(C_Vec3)()
    p_tris = ctypes.POINTER(C_TriIndices)()
    p_edges = ctypes.POINTER(C_EdgeIndices)()
    n_verts = ctypes.c_int32(0)
    n_tris = ctypes.c_int32(0)
    n_edges = ctypes.c_int32(0)
    aabb = C_AABB()

    res = _DLL_HANDLE.cad_core_generate_box(
        dx, dy, dz,
        ctypes.byref(p_verts), ctypes.byref(n_verts),
        ctypes.byref(p_norms),
        ctypes.byref(p_tris), ctypes.byref(n_tris),
        ctypes.byref(p_edges), ctypes.byref(n_edges),
        ctypes.byref(aabb)
    )

    if res != 1 or n_verts.value <= 0:
        return None

    # Copy to contiguous NumPy arrays
    verts = np.ctypeslib.as_array(ctypes.cast(p_verts, ctypes.POINTER(ctypes.c_float)), shape=(n_verts.value, 3)).copy()
    norms = np.ctypeslib.as_array(ctypes.cast(p_norms, ctypes.POINTER(ctypes.c_float)), shape=(n_verts.value, 3)).copy()
    tris = np.ctypeslib.as_array(ctypes.cast(p_tris, ctypes.POINTER(ctypes.c_int32)), shape=(n_tris.value, 3)).copy()
    edge_pairs = np.ctypeslib.as_array(ctypes.cast(p_edges, ctypes.POINTER(ctypes.c_int32)), shape=(n_edges.value, 2)).copy()

    # Free C++ buffers
    _DLL_HANDLE.cad_core_free_buffer(p_verts)
    _DLL_HANDLE.cad_core_free_buffer(p_norms)
    _DLL_HANDLE.cad_core_free_buffer(p_tris)
    _DLL_HANDLE.cad_core_free_buffer(p_edges)

    # Format edges as (K, 2, 3) line segments
    c = [
        (-dx/2, -dy/2, -dz/2), (dx/2, -dy/2, -dz/2), (dx/2, dy/2, -dz/2), (-dx/2, dy/2, -dz/2),
        (-dx/2, -dy/2, dz/2), (dx/2, -dy/2, dz/2), (dx/2, dy/2, dz/2), (-dx/2, dy/2, dz/2),
    ]
    edges = np.array([[c[i], c[j]] for i, j in edge_pairs], dtype=np.float32)

    return verts, norms, tris, edges


def cpp_generate_cylinder(radius: float, height: float, segments: int = 36) -> Optional[Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    """Generates cylinder mesh via C++ Core."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return None

    p_verts = ctypes.POINTER(C_Vec3)()
    p_norms = ctypes.POINTER(C_Vec3)()
    p_tris = ctypes.POINTER(C_TriIndices)()
    p_edges = ctypes.POINTER(C_EdgeIndices)()
    n_verts = ctypes.c_int32(0)
    n_tris = ctypes.c_int32(0)
    n_edges = ctypes.c_int32(0)
    aabb = C_AABB()

    res = _DLL_HANDLE.cad_core_generate_cylinder(
        radius, height, segments,
        ctypes.byref(p_verts), ctypes.byref(n_verts),
        ctypes.byref(p_norms),
        ctypes.byref(p_tris), ctypes.byref(n_tris),
        ctypes.byref(p_edges), ctypes.byref(n_edges),
        ctypes.byref(aabb)
    )

    if res != 1 or n_verts.value <= 0:
        return None

    verts = np.ctypeslib.as_array(ctypes.cast(p_verts, ctypes.POINTER(ctypes.c_float)), shape=(n_verts.value, 3)).copy()
    norms = np.ctypeslib.as_array(ctypes.cast(p_norms, ctypes.POINTER(ctypes.c_float)), shape=(n_verts.value, 3)).copy()
    tris = np.ctypeslib.as_array(ctypes.cast(p_tris, ctypes.POINTER(ctypes.c_int32)), shape=(n_tris.value, 3)).copy()
    edge_pairs = np.ctypeslib.as_array(ctypes.cast(p_edges, ctypes.POINTER(ctypes.c_int32)), shape=(n_edges.value, 2)).copy()

    _DLL_HANDLE.cad_core_free_buffer(p_verts)
    _DLL_HANDLE.cad_core_free_buffer(p_norms)
    _DLL_HANDLE.cad_core_free_buffer(p_tris)
    _DLL_HANDLE.cad_core_free_buffer(p_edges)

    edges = np.array([[verts[i], verts[j]] for i, j in edge_pairs], dtype=np.float32)
    return verts, norms, tris, edges


def cpp_generate_sphere(radius: float, rings: int = 18, sectors: int = 36) -> Optional[Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    """Generates sphere mesh via C++ Core."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return None

    p_verts = ctypes.POINTER(C_Vec3)()
    p_norms = ctypes.POINTER(C_Vec3)()
    p_tris = ctypes.POINTER(C_TriIndices)()
    p_edges = ctypes.POINTER(C_EdgeIndices)()
    n_verts = ctypes.c_int32(0)
    n_tris = ctypes.c_int32(0)
    n_edges = ctypes.c_int32(0)
    aabb = C_AABB()

    res = _DLL_HANDLE.cad_core_generate_sphere(
        radius, rings, sectors,
        ctypes.byref(p_verts), ctypes.byref(n_verts),
        ctypes.byref(p_norms),
        ctypes.byref(p_tris), ctypes.byref(n_tris),
        ctypes.byref(p_edges), ctypes.byref(n_edges),
        ctypes.byref(aabb)
    )

    if res != 1 or n_verts.value <= 0:
        return None

    verts = np.ctypeslib.as_array(ctypes.cast(p_verts, ctypes.POINTER(ctypes.c_float)), shape=(n_verts.value, 3)).copy()
    norms = np.ctypeslib.as_array(ctypes.cast(p_norms, ctypes.POINTER(ctypes.c_float)), shape=(n_verts.value, 3)).copy()
    tris = np.ctypeslib.as_array(ctypes.cast(p_tris, ctypes.POINTER(ctypes.c_int32)), shape=(n_tris.value, 3)).copy()
    edge_pairs = np.ctypeslib.as_array(ctypes.cast(p_edges, ctypes.POINTER(ctypes.c_int32)), shape=(n_edges.value, 2)).copy()

    _DLL_HANDLE.cad_core_free_buffer(p_verts)
    _DLL_HANDLE.cad_core_free_buffer(p_norms)
    _DLL_HANDLE.cad_core_free_buffer(p_tris)
    _DLL_HANDLE.cad_core_free_buffer(p_edges)

    edges = np.array([[verts[i], verts[j]] for i, j in edge_pairs], dtype=np.float32)
    return verts, norms, tris, edges


def cpp_calculate_normals(verts: np.ndarray, tris: np.ndarray) -> Optional[np.ndarray]:
    """Calculates vertex normals via C++ Core."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return None

    v_contig = np.ascontiguousarray(verts, dtype=np.float32)
    t_contig = np.ascontiguousarray(tris, dtype=np.int32)
    out_normals = np.zeros_like(v_contig)

    _DLL_HANDLE.cad_core_calculate_normals(
        v_contig.ctypes.data_as(ctypes.c_void_p), len(v_contig),
        t_contig.ctypes.data_as(ctypes.c_void_p), len(t_contig),
        out_normals.ctypes.data_as(ctypes.c_void_p),
    )
    return out_normals


def cpp_raycast_mesh(ray_origin: np.ndarray, ray_dir: np.ndarray,
                     obj_pos: np.ndarray, verts: np.ndarray,
                     tris: np.ndarray, cached_aabb: Optional[Tuple[np.ndarray, np.ndarray]] = None) -> Optional[dict]:
    """
    Performs fast C++ Möller-Trumbore raycasting with AABB early-out.
    Returns dict(hit=bool, t=float, face_index=int, hit_point=ndarray, normal=ndarray) or None.
    """
    if not is_cpp_active() or not _DLL_HANDLE:
        return None

    ray = C_Ray3D(
        C_Vec3.from_numpy(ray_origin),
        C_Vec3.from_numpy(ray_dir)
    )
    pos = C_Vec3.from_numpy(obj_pos)
    v_contig = np.ascontiguousarray(verts, dtype=np.float32)
    t_contig = np.ascontiguousarray(tris, dtype=np.int32)

    aabb = None
    if cached_aabb is not None:
        bmin, bmax = cached_aabb
        c_aabb = C_AABB()
        c_aabb.min_pt = C_Vec3.from_numpy(bmin)
        c_aabb.max_pt = C_Vec3.from_numpy(bmax)
        c_aabb.center = C_Vec3.from_numpy((bmin + bmax) * 0.5)
        c_aabb.size = C_Vec3.from_numpy(bmax - bmin)
        c_aabb.radius = float(np.linalg.norm(bmax - bmin) * 0.5)
        aabb = ctypes.byref(c_aabb)

    hit_res = C_HitResult()
    hit = _DLL_HANDLE.cad_core_raycast_mesh(
        ctypes.byref(ray),
        ctypes.byref(pos),
        v_contig.ctypes.data_as(ctypes.c_void_p), len(v_contig),
        t_contig.ctypes.data_as(ctypes.c_void_p), len(t_contig),
        aabb,
        ctypes.byref(hit_res)
    )

    if hit != 1:
        return {"hit": False, "t": float("inf"), "face_index": -1}

    return {
        "hit": True,
        "t": float(hit_res.t),
        "face_index": int(hit_res.face_index),
        "hit_point": hit_res.hit_point.to_numpy(),
        "normal": hit_res.normal.to_numpy(),
    }


def cpp_test_window_selection(screen_pts_xy: np.ndarray,
                              rect_left: float, rect_top: float,
                              rect_right: float, rect_bottom: float) -> Optional[bool]:
    """Tests if all screen points lie inside 2D window rectangle."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return None

    pts_contig = np.ascontiguousarray(screen_pts_xy, dtype=np.float32)
    point_count = len(pts_contig)
    res = _DLL_HANDLE.cad_core_test_window_selection(
        pts_contig.ctypes.data_as(ctypes.c_void_p), point_count,
        rect_left, rect_top, rect_right, rect_bottom
    )
    return bool(res == 1)


def cpp_test_crossing_selection(screen_pts_xy: np.ndarray,
                                edges: Optional[np.ndarray],
                                rect_left: float, rect_top: float,
                                rect_right: float, rect_bottom: float) -> Optional[bool]:
    """Tests if any screen point or edge crosses 2D window rectangle."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return None

    pts_contig = np.ascontiguousarray(screen_pts_xy, dtype=np.float32)
    point_count = len(pts_contig)

    p_edges = None
    edge_count = 0
    if edges is not None and len(edges) > 0:
        edges_contig = np.ascontiguousarray(edges, dtype=np.int32)
        p_edges = edges_contig.ctypes.data_as(ctypes.c_void_p)
        edge_count = len(edges_contig)

    res = _DLL_HANDLE.cad_core_test_crossing_selection(
        pts_contig.ctypes.data_as(ctypes.c_void_p), point_count,
        p_edges, edge_count,
        rect_left, rect_top, rect_right, rect_bottom
    )
    return bool(res == 1)


def cpp_cluster_mesh(verts: np.ndarray, tris: np.ndarray, grid_size: float) -> Optional[Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    """Performs 3D voxel spatial vertex clustering decimation via C++ Core."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return None

    v_contig = np.ascontiguousarray(verts, dtype=np.float32)
    t_contig = np.ascontiguousarray(tris, dtype=np.int32)

    p_verts = ctypes.POINTER(C_Vec3)()
    p_norms = ctypes.POINTER(C_Vec3)()
    p_tris = ctypes.POINTER(C_TriIndices)()
    p_edges = ctypes.POINTER(C_EdgeIndices)()
    n_verts = ctypes.c_int32(0)
    n_tris = ctypes.c_int32(0)
    n_edges = ctypes.c_int32(0)

    res = _DLL_HANDLE.cad_core_cluster_mesh(
        v_contig.ctypes.data_as(ctypes.c_void_p), len(v_contig),
        t_contig.ctypes.data_as(ctypes.c_void_p), len(t_contig),
        float(grid_size),
        ctypes.byref(p_verts), ctypes.byref(n_verts),
        ctypes.byref(p_norms),
        ctypes.byref(p_tris), ctypes.byref(n_tris),
        ctypes.byref(p_edges), ctypes.byref(n_edges)
    )

    if res != 1 or n_verts.value <= 0:
        return None

    out_verts = np.ctypeslib.as_array(ctypes.cast(p_verts, ctypes.POINTER(ctypes.c_float)), shape=(n_verts.value, 3)).copy()
    out_norms = np.ctypeslib.as_array(ctypes.cast(p_norms, ctypes.POINTER(ctypes.c_float)), shape=(n_verts.value, 3)).copy()
    out_tris = np.ctypeslib.as_array(ctypes.cast(p_tris, ctypes.POINTER(ctypes.c_int32)), shape=(n_tris.value, 3)).copy()
    edge_pairs = np.ctypeslib.as_array(ctypes.cast(p_edges, ctypes.POINTER(ctypes.c_int32)), shape=(n_edges.value, 2)).copy()

    _DLL_HANDLE.cad_core_free_buffer(p_verts)
    _DLL_HANDLE.cad_core_free_buffer(p_norms)
    _DLL_HANDLE.cad_core_free_buffer(p_tris)
    _DLL_HANDLE.cad_core_free_buffer(p_edges)

    edges = np.array([[out_verts[i], out_verts[j]] for i, j in edge_pairs], dtype=np.float32) if len(edge_pairs) > 0 else np.zeros((0, 2, 3), dtype=np.float32)
    return out_verts, out_norms, out_tris, edges


def cpp_batch_translate(verts: np.ndarray, dx: float, dy: float, dz: float) -> bool:
    """In-place fast SIMD batch translation of vertices."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return False
    if not verts.flags["C_CONTIGUOUS"]:
        verts = np.ascontiguousarray(verts, dtype=np.float32)
    _DLL_HANDLE.cad_core_batch_translate(verts.ctypes.data_as(ctypes.c_void_p), len(verts), dx, dy, dz)
    return True


def cpp_batch_rotate(verts: np.ndarray, pivot: np.ndarray, axis: np.ndarray, angle_rad: float) -> bool:
    """In-place Rodrigues' rotation of vertices around arbitrary 3D axis."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return False
    if not verts.flags["C_CONTIGUOUS"]:
        verts = np.ascontiguousarray(verts, dtype=np.float32)
    p_pivot = C_Vec3.from_numpy(pivot)
    p_axis = C_Vec3.from_numpy(axis)
    _DLL_HANDLE.cad_core_batch_rotate(
        verts.ctypes.data_as(ctypes.c_void_p), len(verts),
        ctypes.byref(p_pivot), ctypes.byref(p_axis), float(angle_rad)
    )
    return True


def cpp_batch_scale(verts: np.ndarray, pivot: np.ndarray, sx: float, sy: float, sz: float) -> bool:
    """In-place batch scaling of vertices about pivot point."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return False
    if not verts.flags["C_CONTIGUOUS"]:
        verts = np.ascontiguousarray(verts, dtype=np.float32)
    p_pivot = C_Vec3.from_numpy(pivot)
    _DLL_HANDLE.cad_core_batch_scale(
        verts.ctypes.data_as(ctypes.c_void_p), len(verts),
        ctypes.byref(p_pivot), float(sx), float(sy), float(sz)
    )
    return True


# ---------------------------------------------------------------------------
# LibreCAD Geometric Math & Precision Snap Wrappers
# ---------------------------------------------------------------------------

def cpp_math_intersect_line_line(p1, p2, p3, p4, segment_only=True, tolerance=1e-5):
    """Calculates intersection between two lines in 2D/3D (LibreCAD RS_Math algorithm)."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return None
    c_p1, c_p2 = C_Vec3.from_numpy(p1), C_Vec3.from_numpy(p2)
    c_p3, c_p4 = C_Vec3.from_numpy(p3), C_Vec3.from_numpy(p4)
    out_pt = C_Vec3()
    ok = _DLL_HANDLE.cad_math_intersect_line_line(
        ctypes.byref(c_p1), ctypes.byref(c_p2),
        ctypes.byref(c_p3), ctypes.byref(c_p4),
        1 if segment_only else 0,
        ctypes.byref(out_pt), float(tolerance)
    )
    return out_pt.to_numpy() if ok else None


def cpp_math_intersect_line_circle(p1, p2, center, radius, segment_only=True, tolerance=1e-5):
    """Calculates intersection points between line and circle (LibreCAD RS_Math algorithm)."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return []
    c_p1, c_p2 = C_Vec3.from_numpy(p1), C_Vec3.from_numpy(p2)
    c_center = C_Vec3.from_numpy(center)
    pt1, pt2 = C_Vec3(), C_Vec3()
    count = _DLL_HANDLE.cad_math_intersect_line_circle(
        ctypes.byref(c_p1), ctypes.byref(c_p2),
        ctypes.byref(c_center), float(radius),
        1 if segment_only else 0,
        ctypes.byref(pt1), ctypes.byref(pt2), float(tolerance)
    )
    if count == 1:
        return [pt1.to_numpy()]
    elif count >= 2:
        return [pt1.to_numpy(), pt2.to_numpy()]
    return []


def cpp_math_intersect_circle_circle(c1, r1, c2, r2, tolerance=1e-5):
    """Calculates intersection points between two circles (LibreCAD RS_Math algorithm)."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return []
    c_c1, c_c2 = C_Vec3.from_numpy(c1), C_Vec3.from_numpy(c2)
    pt1, pt2 = C_Vec3(), C_Vec3()
    count = _DLL_HANDLE.cad_math_intersect_circle_circle(
        ctypes.byref(c_c1), float(r1),
        ctypes.byref(c_c2), float(r2),
        ctypes.byref(pt1), ctypes.byref(pt2), float(tolerance)
    )
    if count == 1:
        return [pt1.to_numpy()]
    elif count >= 2:
        return [pt1.to_numpy(), pt2.to_numpy()]
    return []


def cpp_math_nearest_point_on_line(pt, l1, l2, clamp_to_segment=True):
    """Calculates nearest projection point from point to line (LibreCAD LC_LineMath algorithm)."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return None
    c_pt, c_l1, c_l2 = C_Vec3.from_numpy(pt), C_Vec3.from_numpy(l1), C_Vec3.from_numpy(l2)
    out_proj = C_Vec3()
    dist_sq = ctypes.c_float(0.0)
    _DLL_HANDLE.cad_math_nearest_point_on_line(
        ctypes.byref(c_pt), ctypes.byref(c_l1), ctypes.byref(c_l2),
        1 if clamp_to_segment else 0,
        ctypes.byref(out_proj), ctypes.byref(dist_sq)
    )
    return out_proj.to_numpy(), float(dist_sq.value)


def cpp_math_calculate_fillet(l1_p1, l1_p2, l2_p1, l2_p2, radius):
    """Calculates corner rounding / fillet arc between two intersecting lines (LibreCAD rs_modification)."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return None
    c_p1, c_p2 = C_Vec3.from_numpy(l1_p1), C_Vec3.from_numpy(l1_p2)
    c_p3, c_p4 = C_Vec3.from_numpy(l2_p1), C_Vec3.from_numpy(l2_p2)
    res = C_FilletResult()
    ok = _DLL_HANDLE.cad_math_calculate_fillet(
        ctypes.byref(c_p1), ctypes.byref(c_p2),
        ctypes.byref(c_p3), ctypes.byref(c_p4),
        float(radius), ctypes.byref(res)
    )
    if not ok:
        return None
    return {
        "success": True,
        "arc_center": res.arc_center.to_numpy(),
        "radius": float(res.radius),
        "tangent_pt1": res.tangent_pt1.to_numpy(),
        "tangent_pt2": res.tangent_pt2.to_numpy(),
        "start_angle_deg": float(res.start_angle_deg),
        "end_angle_deg": float(res.end_angle_deg),
    }


def cpp_math_calculate_chamfer(l1_p1, l1_p2, l2_p1, l2_p2, dist1, dist2):
    """Calculates chamfer / bevel endpoints between two lines (LibreCAD rs_modification)."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return None
    c_p1, c_p2 = C_Vec3.from_numpy(l1_p1), C_Vec3.from_numpy(l1_p2)
    c_p3, c_p4 = C_Vec3.from_numpy(l2_p1), C_Vec3.from_numpy(l2_p2)
    res = C_ChamferResult()
    ok = _DLL_HANDLE.cad_math_calculate_chamfer(
        ctypes.byref(c_p1), ctypes.byref(c_p2),
        ctypes.byref(c_p3), ctypes.byref(c_p4),
        float(dist1), float(dist2), ctypes.byref(res)
    )
    if not ok:
        return None
    return {
        "success": True,
        "chamfer_pt1": res.chamfer_pt1.to_numpy(),
        "chamfer_pt2": res.chamfer_pt2.to_numpy(),
    }


def cpp_math_eval_expression(expr_str: str):
    """Evaluates mathematical formula string in C++ (LibreCAD muParser concept)."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return None, False
    ok_flag = ctypes.c_int32(0)
    c_str = expr_str.encode("utf-8")
    val = _DLL_HANDLE.cad_math_eval_expression(c_str, ctypes.byref(ok_flag))
    return float(val), bool(ok_flag.value)


def cpp_snap_find_best(cursor_world, aperture_dist, active_mask, lines_list, circles_list, ref_point=None):
    """Precision OSNAP engine finding closest geometric snap point (LibreCAD RS_Snapper algorithm)."""
    if not is_cpp_active() or not _DLL_HANDLE:
        return None
    c_cursor = C_Vec3.from_numpy(cursor_world)
    c_ref = ctypes.byref(C_Vec3.from_numpy(ref_point)) if ref_point is not None else None

    # Pack lines
    n_lines = len(lines_list)
    line_arr = (C_LineSegment3D * n_lines)() if n_lines > 0 else None
    for idx, (lp1, lp2, eid) in enumerate(lines_list):
        line_arr[idx].p1 = C_Vec3.from_numpy(lp1)
        line_arr[idx].p2 = C_Vec3.from_numpy(lp2)
        line_arr[idx].entity_id = int(eid)

    # Pack circles
    n_circ = len(circles_list)
    circ_arr = (C_CircleData3D * n_circ)() if n_circ > 0 else None
    for idx, (c_center, r, norm, eid) in enumerate(circles_list):
        circ_arr[idx].center = C_Vec3.from_numpy(c_center)
        circ_arr[idx].radius = float(r)
        circ_arr[idx].normal = C_Vec3.from_numpy(norm)
        circ_arr[idx].entity_id = int(eid)

    out_snap = C_CadSnapResult()
    snapped = _DLL_HANDLE.cad_snap_find_best_snap(
        ctypes.byref(c_cursor), float(aperture_dist), ctypes.c_uint32(active_mask),
        line_arr, n_lines,
        circ_arr, n_circ,
        c_ref, ctypes.byref(out_snap)
    )
    if not snapped:
        return None

    return {
        "snapped": True,
        "snap_type": int(out_snap.snap_type),
        "snap_point": out_snap.snap_point.to_numpy(),
        "distance": float(np.sqrt(max(0.0, out_snap.distance_sq))),
        "entity_id": int(out_snap.entity_id),
    }
