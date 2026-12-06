# -*- coding: utf-8 -*-
"""
MyCAD Core Geometry Module
Provides geometric primitives, mesh representation, and OCCT/USD-Brep bridging interfaces.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
import numpy as np

try:
    from .computation_engine import ComputationEngine
except (ImportError, ValueError):
    from core.computation_engine import ComputationEngine


@dataclass
class MeshData:
    """Stores triangle vertices, normals, and sharp edge line segments for 3D rendering."""
    vertices: np.ndarray = field(default_factory=lambda: np.zeros((0, 3), dtype=np.float32))
    normals: np.ndarray = field(default_factory=lambda: np.zeros((0, 3), dtype=np.float32))
    triangles: np.ndarray = field(default_factory=lambda: np.zeros((0, 3), dtype=np.uint32))
    edges: np.ndarray = field(default_factory=lambda: np.zeros((0, 2, 3), dtype=np.float32))
    _cached_bb: tuple[np.ndarray, np.ndarray] | None = field(default=None, init=False, repr=False)

    def clone(self) -> 'MeshData':
        return MeshData(
            vertices=self.vertices.copy(),
            normals=self.normals.copy(),
            triangles=self.triangles.copy(),
            edges=self.edges.copy()
        )

    @property
    def bounding_box(self) -> tuple[np.ndarray, np.ndarray]:
        if self._cached_bb is not None:
            return self._cached_bb
        if len(self.vertices) == 0:
            self._cached_bb = (np.zeros(3, dtype=np.float32), np.zeros(3, dtype=np.float32))
        else:
            self._cached_bb = (self.vertices.min(axis=0).astype(np.float32), self.vertices.max(axis=0).astype(np.float32))
        return self._cached_bb


def create_box_mesh(dx: float, dy: float, dz: float, center: bool = True) -> MeshData:
    """Generates a rectangular box with solid faces and crisp CAD boundary edges."""
    mesh = ComputationEngine.generate_box(dx, dy, dz)
    if not center:
        ComputationEngine.batch_translate(mesh.vertices, dx / 2.0, dy / 2.0, dz / 2.0)
        if len(mesh.edges) > 0:
            mesh.edges += np.array([dx / 2.0, dy / 2.0, dz / 2.0], dtype=np.float32)
    return mesh


def create_cylinder_mesh(radius: float, height: float, segments: int = 48, center: bool = True) -> MeshData:
    """Generates a cylinder standing upright along the Z axis (AutoCAD WCS standard) with circular caps and smooth side curvature."""
    radius = max(0.01, float(radius))
    height = max(0.01, float(height))
    segments = max(8, int(segments))

    z0 = -height / 2.0 if center else 0.0
    z1 = height / 2.0 if center else height

    raw_verts = []
    raw_normals = []
    raw_tris = []
    top_rim, bot_rim = [], []

    angles = [2.0 * math.pi * i / segments for i in range(segments)]
    for a in angles:
        nx, ny = math.cos(a), math.sin(a)
        top_rim.append((radius * nx, radius * ny, z1))
        bot_rim.append((radius * nx, radius * ny, z0))

    for i in range(segments):
        next_i = (i + 1) % segments
        a0, a1 = angles[i], angles[next_i]
        n0x, n0y = math.cos(a0), math.sin(a0)
        n1x, n1y = math.cos(a1), math.sin(a1)
        p0 = (radius * n0x, radius * n0y, z0)
        p1 = (radius * n1x, radius * n1y, z0)
        p2 = (radius * n1x, radius * n1y, z1)
        p3 = (radius * n0x, radius * n0y, z1)

        idx = len(raw_verts)
        raw_verts.extend([p0, p1, p2, p3])
        raw_normals.extend([(n0x, n0y, 0.0), (n1x, n1y, 0.0), (n1x, n1y, 0.0), (n0x, n0y, 0.0)])
        raw_tris.append([idx, idx + 1, idx + 2])
        raw_tris.append([idx, idx + 2, idx + 3])

    top_center = len(raw_verts)
    raw_verts.append((0.0, 0.0, z1))
    raw_normals.append((0.0, 0.0, 1.0))
    cap_top = len(raw_verts)
    for p in top_rim:
        raw_verts.append(p)
        raw_normals.append((0.0, 0.0, 1.0))
    for i in range(segments):
        raw_tris.append([top_center, cap_top + i, cap_top + ((i + 1) % segments)])

    bot_center = len(raw_verts)
    raw_verts.append((0.0, 0.0, z0))
    raw_normals.append((0.0, 0.0, -1.0))
    cap_bot = len(raw_verts)
    for p in bot_rim:
        raw_verts.append(p)
        raw_normals.append((0.0, 0.0, -1.0))
    for i in range(segments):
        raw_tris.append([bot_center, cap_bot + ((i + 1) % segments), cap_bot + i])

    edges_list = []
    for i in range(segments):
        next_i = (i + 1) % segments
        edges_list.append([top_rim[i], top_rim[next_i]])
        edges_list.append([bot_rim[i], bot_rim[next_i]])
    # AutoCAD ISOLINES: 16 longitudinal ribs along cylinder height
    iso_step = max(1, segments // 16)
    for i in range(0, segments, iso_step):
        edges_list.append([bot_rim[i], top_rim[i]])
    # Intermediate cross-sectional waist ring
    z_mid = (z0 + z1) * 0.5
    for i in range(segments):
        next_i = (i + 1) % segments
        edges_list.append([(top_rim[i][0], top_rim[i][1], z_mid), (top_rim[next_i][0], top_rim[next_i][1], z_mid)])

    return MeshData(
        vertices=np.array(raw_verts, dtype=np.float32),
        normals=np.array(raw_normals, dtype=np.float32),
        triangles=np.array(raw_tris, dtype=np.int32),
        edges=np.array(edges_list, dtype=np.float32)
    )


def create_sphere_mesh(radius: float, lat_segments: int = 18, lon_segments: int = 36) -> MeshData:
    """Generates a sphere with smooth normals."""
    return ComputationEngine.generate_sphere(radius, rings=lat_segments, sectors=lon_segments)


def create_line_mesh(p1: tuple[float, float, float] | np.ndarray,
                     p2: tuple[float, float, float] | np.ndarray) -> MeshData:
    """Generates a 2D/3D Line segment entity for CAD wireframe."""
    v1 = np.array(p1, dtype=np.float32)
    v2 = np.array(p2, dtype=np.float32)
    pts = np.vstack([v1, v2])
    edges = np.array([[v1, v2]], dtype=np.float32)
    return MeshData(
        vertices=pts,
        normals=np.zeros_like(pts),
        triangles=np.zeros((0, 3), dtype=np.int32),
        edges=edges
    )


def _get_plane_basis(normal: tuple[float, float, float] | np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Computes orthonormal basis (u, v, n) for a given 3D plane normal vector (AutoCAD WCS Z-up)."""
    n = np.array(normal, dtype=np.float32)
    nl = float(np.linalg.norm(n))
    if nl < 1e-5:
        n = np.array([0.0, 0.0, 1.0], dtype=np.float32)
    else:
        n = n / nl

    if abs(n[2]) > 0.85:
        ref = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    else:
        ref = np.array([0.0, 0.0, 1.0], dtype=np.float32)

    u = ref - np.dot(ref, n) * n
    ul = float(np.linalg.norm(u))
    if ul < 1e-5:
        u = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    else:
        u = u / ul

    v = np.cross(n, u)
    vl = float(np.linalg.norm(v))
    if vl > 1e-5:
        v = v / vl
    return u, v, n


def create_circle_mesh(radius: float, segments: int = 64,
                       normal: tuple[float, float, float] = (0.0, 0.0, 1.0)) -> MeshData:
    """Generates an AutoCAD Circle curve entity in the 3D plane defined by normal (default: XY ground plane)."""
    u, v, _ = _get_plane_basis(normal)
    thetas = np.linspace(0, 2 * np.pi, segments, endpoint=False)
    pts = np.zeros((segments, 3), dtype=np.float32)
    for i, th in enumerate(thetas):
        pts[i] = radius * (math.cos(th) * u + math.sin(th) * v)
    edges = np.zeros((segments, 2, 3), dtype=np.float32)
    for i in range(segments):
        edges[i, 0] = pts[i]
        edges[i, 1] = pts[(i + 1) % segments]
    return MeshData(
        vertices=pts,
        normals=np.zeros_like(pts),
        triangles=np.zeros((0, 3), dtype=np.int32),
        edges=edges
    )


def create_arc_mesh(radius: float, start_deg: float, end_deg: float, segments: int = 48,
                    normal: tuple[float, float, float] = (0.0, 0.0, 1.0)) -> MeshData:
    """Generates an AutoCAD Arc curve entity in the 3D plane defined by normal from start_deg to end_deg."""
    u, v, _ = _get_plane_basis(normal)
    s_rad = np.radians(start_deg)
    e_rad = np.radians(end_deg)
    if e_rad < s_rad:
        e_rad += 2 * np.pi
    thetas = np.linspace(s_rad, e_rad, segments)
    pts = np.zeros((segments, 3), dtype=np.float32)
    for i, th in enumerate(thetas):
        pts[i] = radius * (math.cos(th) * u + math.sin(th) * v)
    edges = np.zeros((segments - 1, 2, 3), dtype=np.float32)
    for i in range(segments - 1):
        edges[i, 0] = pts[i]
        edges[i, 1] = pts[i + 1]
    return MeshData(
        vertices=pts,
        normals=np.zeros_like(pts),
        triangles=np.zeros((0, 3), dtype=np.int32),
        edges=edges
    )


def create_3point_arc_mesh(p1: np.ndarray | tuple, p2: np.ndarray | tuple, p3: np.ndarray | tuple,
                           segments: int = 48) -> tuple[MeshData, np.ndarray, float, float, float, np.ndarray]:
    """
    Computes exact 3D circumcircle and samples arc passing through p1 -> p2 -> p3 in 3D space.
    Returns: (mesh, center, radius, start_angle_deg, end_angle_deg, normal)
    where mesh.vertices are coordinates relative to center.
    """
    p1 = np.array(p1, dtype=np.float32)
    p2 = np.array(p2, dtype=np.float32)
    p3 = np.array(p3, dtype=np.float32)

    v1 = p2 - p1
    v2 = p3 - p1
    norm = np.cross(v1, v2)
    n_len = float(np.linalg.norm(norm))

    if n_len < 1e-4:
        center = (p1 + p3) * 0.5
        radius = float(np.linalg.norm(p3 - p1) * 0.5)
        rel1 = p1 - center
        rel3 = p3 - center
        seg = np.array([[rel1, rel3]], dtype=np.float32)
        mesh = MeshData(
            vertices=np.array([rel1, rel3], dtype=np.float32),
            normals=np.zeros((2, 3), dtype=np.float32),
            triangles=np.zeros((0, 3), dtype=np.int32),
            edges=seg
        )
        return mesh, center, radius, 0.0, 180.0, np.array([0.0, 1.0, 0.0], dtype=np.float32)

    t1 = np.dot(v1, v1) * np.cross(v2, norm)
    t2 = np.dot(v2, v2) * np.cross(norm, v1)
    center = p1 + (t1 + t2) / (2.0 * (n_len ** 2))
    radius = float(np.linalg.norm(p1 - center))

    u = (p1 - center) / max(1e-5, radius)
    n_unit = norm / n_len
    v = np.cross(n_unit, u)

    ang3 = math.atan2(float(np.dot(p3 - center, v)), float(np.dot(p3 - center, u)))
    if ang3 < 0:
        ang3 += 2.0 * math.pi

    arc_pts = []
    for i in range(segments + 1):
        t = float(i) / segments
        cur_ang = t * ang3
        pt_rel = radius * (math.cos(cur_ang) * u + math.sin(cur_ang) * v)
        arc_pts.append(pt_rel)

    arc_pts = np.array(arc_pts, dtype=np.float32)
    edges = np.stack([arc_pts[:-1], arc_pts[1:]], axis=1)

    mesh = MeshData(
        vertices=arc_pts,
        normals=np.zeros((len(arc_pts), 3), dtype=np.float32),
        triangles=np.zeros((0, 3), dtype=np.int32),
        edges=edges
    )
    sa = 0.0
    ea = float(math.degrees(ang3))
    return mesh, center, radius, sa, ea, n_unit


def create_cone_mesh(radius_base: float, radius_top: float, height: float,
                     segments: int = 48) -> MeshData:
    """
    AutoCAD CONE Command: Generates a 3D Cone / Frustum Solid Mesh.
    If radius_top == 0.0, generates a pointed cone.
    """
    radius_base = max(0.01, float(radius_base))
    radius_top = max(0.0, float(radius_top))
    height = max(0.01, float(height))

    verts: list[list[float]] = []
    normals: list[list[float]] = []
    tris: list[list[int]] = []
    edges: list[list[list[float]]] = []

    # 1. Base Disk (XY ground plane at Z = 0)
    base_center_idx = len(verts)
    verts.append([0.0, 0.0, 0.0])
    normals.append([0.0, 0.0, -1.0])

    base_ring_start = len(verts)
    for i in range(segments):
        th = 2.0 * math.pi * i / segments
        verts.append([radius_base * math.cos(th), radius_base * math.sin(th), 0.0])
        normals.append([0.0, 0.0, -1.0])

    for i in range(segments):
        nxt = (i + 1) % segments
        tris.append([base_center_idx, base_ring_start + nxt, base_ring_start + i])
        edges.append([
            [radius_base * math.cos(2.0 * math.pi * i / segments), radius_base * math.sin(2.0 * math.pi * i / segments), 0.0],
            [radius_base * math.cos(2.0 * math.pi * nxt / segments), radius_base * math.sin(2.0 * math.pi * nxt / segments), 0.0]
        ])

    # 2. Side Walls (Extending along +Z axis)
    side_base_start = len(verts)
    slant_angle = math.atan2(radius_base - radius_top, height)
    cos_s = math.cos(slant_angle)
    sin_s = math.sin(slant_angle)

    for i in range(segments):
        th = 2.0 * math.pi * i / segments
        ct = math.cos(th)
        st = math.sin(th)
        verts.append([radius_base * ct, radius_base * st, 0.0])
        normals.append([cos_s * ct, cos_s * st, sin_s])
        verts.append([radius_top * ct, radius_top * st, height])
        normals.append([cos_s * ct, cos_s * st, sin_s])

    for i in range(segments):
        b0 = side_base_start + 2 * i
        t0 = b0 + 1
        b1 = side_base_start + 2 * ((i + 1) % segments)
        t1 = b1 + 1
        if radius_top > 1e-4:
            tris.append([b0, b1, t0])
            tris.append([t0, b1, t1])
        else:
            tris.append([b0, b1, t0])
        iso_step = max(1, segments // 16)
        if i % iso_step == 0:
            edges.append([verts[b0], verts[t0]])

    # 3. Top Disk (if frustum)
    if radius_top > 1e-4:
        top_center_idx = len(verts)
        verts.append([0.0, 0.0, height])
        normals.append([0.0, 0.0, 1.0])
        top_ring_start = len(verts)
        for i in range(segments):
            th = 2.0 * math.pi * i / segments
            verts.append([radius_top * math.cos(th), radius_top * math.sin(th), height])
            normals.append([0.0, 0.0, 1.0])
        for i in range(segments):
            nxt = (i + 1) % segments
            tris.append([top_center_idx, top_ring_start + i, top_ring_start + nxt])
            edges.append([
                [radius_top * math.cos(2.0 * math.pi * i / segments), radius_top * math.sin(2.0 * math.pi * i / segments), height],
                [radius_top * math.cos(2.0 * math.pi * nxt / segments), radius_top * math.sin(2.0 * math.pi * nxt / segments), height]
            ])

    return MeshData(
        vertices=np.array(verts, dtype=np.float32),
        normals=np.array(normals, dtype=np.float32),
        triangles=np.array(tris, dtype=np.int32),
        edges=np.array(edges, dtype=np.float32)
    )


def create_pyramid_mesh(sides: int = 4, radius: float = 15.0, height: float = 25.0) -> MeshData:
    """
    AutoCAD PYRAMID Command: Generates a 3D Pyramid Solid Mesh with N-sided regular polygonal base on XY plane and height along +Z.
    """
    sides = max(3, int(sides))
    radius = max(0.01, float(radius))
    height = max(0.01, float(height))

    verts: list[list[float]] = []
    normals: list[list[float]] = []
    tris: list[list[int]] = []
    edges: list[list[list[float]]] = []

    base_center = [0.0, 0.0, 0.0]
    apex = [0.0, 0.0, height]

    base_pts = []
    rot_offset = (math.pi / sides) if sides == 4 else 0.0
    for i in range(sides):
        th = 2.0 * math.pi * i / sides + rot_offset
        base_pts.append([radius * math.cos(th), radius * math.sin(th), 0.0])

    # Base face
    b_center_idx = len(verts)
    verts.append(base_center)
    normals.append([0.0, 0.0, -1.0])
    b_start = len(verts)
    for p in base_pts:
        verts.append(p)
        normals.append([0.0, 0.0, -1.0])
    for i in range(sides):
        nxt = (i + 1) % sides
        tris.append([b_center_idx, b_start + nxt, b_start + i])
        edges.append([base_pts[i], base_pts[nxt]])

    # Side triangular faces
    for i in range(sides):
        nxt = (i + 1) % sides
        p0 = np.array(base_pts[i], dtype=np.float32)
        p1 = np.array(base_pts[nxt], dtype=np.float32)
        p2 = np.array(apex, dtype=np.float32)
        fn = np.cross(p1 - p0, p2 - p0)
        norm_val = np.linalg.norm(fn)
        fn = fn / max(1e-6, norm_val)
        idx = len(verts)
        verts.extend([p0.tolist(), p1.tolist(), p2.tolist()])
        normals.extend([fn.tolist(), fn.tolist(), fn.tolist()])
        tris.append([idx, idx + 1, idx + 2])
        edges.append([p0.tolist(), p2.tolist()])

    return MeshData(
        vertices=np.array(verts, dtype=np.float32),
        normals=np.array(normals, dtype=np.float32),
        triangles=np.array(tris, dtype=np.int32),
        edges=np.array(edges, dtype=np.float32)
    )


def create_wedge_mesh(dx: float = 20.0, dy: float = 10.0, dz: float = 15.0) -> MeshData:
    """
    AutoCAD WEDGE Command: Generates a 3D Right-Angled Wedge Solid Mesh.
    Slopes downwards along the X-axis from height dz at X=0 to height 0 at X=dx.
    """
    dx, dy, dz = max(0.01, float(dx)), max(0.01, float(dy)), max(0.01, float(dz))
    v = np.array([
        [0.0, 0.0, 0.0],  # 0
        [dx, 0.0, 0.0],   # 1
        [dx, dy, 0.0],    # 2
        [0.0, dy, 0.0],   # 3
        [0.0, 0.0, dz],   # 4
        [0.0, dy, dz]     # 5
    ], dtype=np.float32)

    # Face definitions with outward normals
    faces = [
        ([0, 2, 1], [0.0, -1.0, 0.0]),
        ([0, 3, 2], [0.0, -1.0, 0.0]),
        ([0, 4, 5], [-1.0, 0.0, 0.0]),
        ([0, 5, 3], [-1.0, 0.0, 0.0]),
        ([0, 1, 4], [0.0, 0.0, -1.0]),
        ([3, 5, 2], [0.0, 0.0, 1.0])
    ]
    # Slanted face normal
    slant_fn = np.cross(v[2] - v[1], v[4] - v[1])
    slant_fn = slant_fn / max(1e-6, np.linalg.norm(slant_fn))
    faces.append(([1, 2, 5], slant_fn.tolist()))
    faces.append(([1, 5, 4], slant_fn.tolist()))

    verts, normals, tris = [], [], []
    for tri_indices, n in faces:
        idx = len(verts)
        for vi in tri_indices:
            verts.append(v[vi].tolist())
            normals.append(n)
        tris.append([idx, idx + 1, idx + 2])

    edges = np.array([
        [v[0], v[1]], [v[1], v[2]], [v[2], v[3]], [v[3], v[0]],
        [v[0], v[4]], [v[3], v[5]], [v[4], v[5]],
        [v[4], v[1]], [v[5], v[2]]
    ], dtype=np.float32)

    return MeshData(
        vertices=np.array(verts, dtype=np.float32),
        normals=np.array(normals, dtype=np.float32),
        triangles=np.array(tris, dtype=np.int32),
        edges=edges
    )


def create_torus_mesh(radius_major: float = 25.0, radius_minor: float = 6.0,
                      seg_major: int = 48, seg_minor: int = 24) -> MeshData:
    """
    AutoCAD TORUS Command: Generates a 3D Torus (Donut) Solid Mesh flat on XY plane along Z-axis.
    """
    radius_major = max(0.01, float(radius_major))
    radius_minor = max(0.01, float(radius_minor))

    verts: list[list[float]] = []
    normals: list[list[float]] = []
    tris: list[list[int]] = []
    edges: list[list[list[float]]] = []

    for i in range(seg_major):
        u = 2.0 * math.pi * i / seg_major
        cos_u = math.cos(u)
        sin_u = math.sin(u)
        for j in range(seg_minor):
            v = 2.0 * math.pi * j / seg_minor
            cos_v = math.cos(v)
            sin_v = math.sin(v)
            x = (radius_major + radius_minor * cos_v) * cos_u
            y = (radius_major + radius_minor * cos_v) * sin_u
            z = radius_minor * sin_v
            verts.append([x, y, z])
            normals.append([cos_v * cos_u, cos_v * sin_u, sin_v])

    for i in range(seg_major):
        next_i = (i + 1) % seg_major
        for j in range(seg_minor):
            next_j = (j + 1) % seg_minor
            p00 = i * seg_minor + j
            p10 = next_i * seg_minor + j
            p01 = i * seg_minor + next_j
            p11 = next_i * seg_minor + next_j
            tris.append([p00, p10, p11])
            tris.append([p00, p11, p01])
            if j == 0 or j == seg_minor // 2:
                edges.append([verts[p00], verts[p10]])
            if i % (max(1, seg_major // 4)) == 0:
                edges.append([verts[p00], verts[p01]])

    return MeshData(
        vertices=np.array(verts, dtype=np.float32),
        normals=np.array(normals, dtype=np.float32),
        triangles=np.array(tris, dtype=np.int32),
        edges=np.array(edges, dtype=np.float32)
    )


def create_polyline_mesh(points: list[np.ndarray | tuple], closed: bool = False) -> MeshData:
    """
    AutoCAD PLINE / POLYLINE Command: Generates a 2D/3D polyline entity.
    """
    pts = [np.array(p, dtype=np.float32) for p in points]
    if len(pts) < 2:
        pts = [np.zeros(3, dtype=np.float32), np.array([10.0, 0.0, 0.0], dtype=np.float32)]

    edge_list = []
    for i in range(len(pts) - 1):
        edge_list.append([pts[i], pts[i + 1]])
    if closed and len(pts) > 2:
        edge_list.append([pts[-1], pts[0]])

    verts = np.array(pts, dtype=np.float32)
    edges = np.array(edge_list, dtype=np.float32)
    normals = np.zeros_like(verts)
    triangles = np.zeros((0, 3), dtype=np.int32)

    return MeshData(vertices=verts, normals=normals, triangles=triangles, edges=edges)


def create_rectangle_mesh(dx: float = 50.0, dy: float = 30.0,
                          normal: tuple[float, float, float] = (0.0, 0.0, 1.0)) -> MeshData:
    """
    AutoCAD RECTANG Command: Generates a 2D Rectangle entity with boundary wireframe and planar surface.
    """
    u, v, n = _get_plane_basis(normal)
    dx = float(dx)
    dy = float(dy)

    p0 = np.zeros(3, dtype=np.float32)
    p1 = (dx * u).astype(np.float32)
    p2 = (dx * u + dy * v).astype(np.float32)
    p3 = (dy * v).astype(np.float32)

    verts = np.array([p0, p1, p2, p3], dtype=np.float32)
    normals = np.tile(n.astype(np.float32), (4, 1))
    tris = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int32)
    edges = np.array([[p0, p1], [p1, p2], [p2, p3], [p3, p0]], dtype=np.float32)

    return MeshData(vertices=verts, normals=normals, triangles=tris, edges=edges)


def create_polygon_mesh(sides: int = 6, radius: float = 25.0,
                        normal: tuple[float, float, float] = (0.0, 0.0, 1.0)) -> MeshData:
    """
    AutoCAD POLYGON Command: Generates an inscribed regular polygon with N sides.
    """
    sides = max(3, int(sides))
    radius = max(0.01, float(radius))
    u, v, n = _get_plane_basis(normal)

    pts = []
    for i in range(sides):
        th = 2.0 * math.pi * i / sides
        p = radius * (math.cos(th) * u + math.sin(th) * v)
        pts.append(p.astype(np.float32))

    verts_list = [np.zeros(3, dtype=np.float32)] + pts
    verts = np.array(verts_list, dtype=np.float32)
    normals = np.tile(n.astype(np.float32), (len(verts), 1))

    tris = []
    edges = []
    for i in range(sides):
        nxt = (i + 1) % sides
        tris.append([0, 1 + i, 1 + nxt])
        edges.append([pts[i], pts[nxt]])

    return MeshData(
        vertices=verts,
        normals=normals,
        triangles=np.array(tris, dtype=np.int32),
        edges=np.array(edges, dtype=np.float32)
    )


def create_ellipse_mesh(radius_major: float = 30.0, radius_minor: float = 15.0,
                        normal: tuple[float, float, float] = (0.0, 0.0, 1.0),
                        segments: int = 64) -> MeshData:
    """
    AutoCAD ELLIPSE Command: Generates a 2D Ellipse entity.
    """
    radius_major = max(0.01, float(radius_major))
    radius_minor = max(0.01, float(radius_minor))
    u, v, n = _get_plane_basis(normal)

    pts = []
    for i in range(segments):
        th = 2.0 * math.pi * i / segments
        p = radius_major * math.cos(th) * u + radius_minor * math.sin(th) * v
        pts.append(p.astype(np.float32))

    verts_list = [np.zeros(3, dtype=np.float32)] + pts
    verts = np.array(verts_list, dtype=np.float32)
    normals = np.tile(n.astype(np.float32), (len(verts), 1))

    tris = []
    edges = []
    for i in range(segments):
        nxt = (i + 1) % segments
        tris.append([0, 1 + i, 1 + nxt])
        edges.append([pts[i], pts[nxt]])

    return MeshData(
        vertices=verts,
        normals=normals,
        triangles=np.array(tris, dtype=np.int32),
        edges=np.array(edges, dtype=np.float32)
    )


def create_point_mesh(size: float = 3.0) -> MeshData:
    """
    AutoCAD POINT Command: Generates a 3D Point marker entity (crosshair).
    """
    s = max(0.1, float(size))
    edges = np.array([
        [[-s, 0.0, 0.0], [s, 0.0, 0.0]],
        [[0.0, -s, 0.0], [0.0, s, 0.0]],
        [[0.0, 0.0, -s], [0.0, 0.0, s]]
    ], dtype=np.float32)
    verts = np.array([
        [0.0, 0.0, 0.0],
        [-s, 0.0, 0.0], [s, 0.0, 0.0],
        [0.0, -s, 0.0], [0.0, s, 0.0],
        [0.0, 0.0, -s], [0.0, 0.0, s]
    ], dtype=np.float32)
    return MeshData(
        vertices=verts,
        normals=np.zeros_like(verts),
        triangles=np.zeros((0, 3), dtype=np.int32),
        edges=edges
    )



# =============================================================================
# AutoCAD Extended Entity Mesh Generators (Ray, XLine, Spline, Helix, MLine, Hatch, etc.)
# =============================================================================

def create_ray_mesh(base_point: tuple[float, float, float] | np.ndarray = (0.0, 0.0, 0.0),
                    direction: tuple[float, float, float] | np.ndarray = (1.0, 0.0, 0.0),
                    length: float = 10000.0) -> MeshData:
    """AutoCAD RAY: Semi-infinite line starting at base_point along direction."""
    p0 = np.array(base_point, dtype=np.float32)
    d = np.array(direction, dtype=np.float32)
    d = d / max(1e-6, float(np.linalg.norm(d)))
    p1 = p0 + d * float(length)
    edges = np.array([[p0, p1]], dtype=np.float32)
    verts = np.array([p0, p1], dtype=np.float32)
    return MeshData(vertices=verts, normals=np.zeros_like(verts), triangles=np.zeros((0, 3), dtype=np.int32), edges=edges)


def create_xline_mesh(base_point: tuple[float, float, float] | np.ndarray = (0.0, 0.0, 0.0),
                      direction: tuple[float, float, float] | np.ndarray = (1.0, 0.0, 0.0),
                      length: float = 10000.0) -> MeshData:
    """AutoCAD XLINE: Infinite construction line passing through base_point along direction."""
    p0 = np.array(base_point, dtype=np.float32)
    d = np.array(direction, dtype=np.float32)
    d = d / max(1e-6, float(np.linalg.norm(d)))
    p_neg = p0 - d * float(length)
    p_pos = p0 + d * float(length)
    edges = np.array([[p_neg, p_pos]], dtype=np.float32)
    verts = np.array([p_neg, p_pos], dtype=np.float32)
    return MeshData(vertices=verts, normals=np.zeros_like(verts), triangles=np.zeros((0, 3), dtype=np.int32), edges=edges)


def create_spline_mesh(control_points: list[np.ndarray | tuple], degree: int = 3, num_samples: int = 64) -> MeshData:
    """AutoCAD SPLINE: Evaluates an open uniform B-Spline curve via de Boor's algorithm."""
    P = np.array(control_points, dtype=np.float32)
    n = len(P) - 1
    p = min(degree, max(1, n))
    if n < 1:
        return create_point_mesh()

    if n < p or n < 2:
        # Linear polyline
        edges = np.stack([P[:-1], P[1:]], axis=1) if len(P) > 1 else np.zeros((0, 2, 3), dtype=np.float32)
        return MeshData(vertices=P, normals=np.zeros_like(P), triangles=np.zeros((0, 3), dtype=np.int32), edges=edges)

    m = n + p + 1
    knots = np.zeros(m + 1, dtype=np.float32)
    knots[p:m - p + 1] = np.linspace(0.0, 1.0, m - 2 * p + 1)
    knots[m - p:] = 1.0

    t_eval = np.linspace(0.0, 1.0, num_samples)
    samples = []
    for t in t_eval:
        if t >= 1.0:
            samples.append(P[-1])
            continue
        k = p
        while k < n and knots[k + 1] <= t:
            k += 1
        d = [P[j].copy() for j in range(k - p, k + 1)]
        for r in range(1, p + 1):
            for j in range(p, r - 1, -1):
                i = j + k - p
                denom = knots[i + p - r + 1] - knots[i]
                alpha = (t - knots[i]) / denom if denom > 1e-7 else 0.0
                d[j] = (1.0 - alpha) * d[j - 1] + alpha * d[j]
        samples.append(d[p])

    verts = np.array(samples, dtype=np.float32)
    edges = np.stack([verts[:-1], verts[1:]], axis=1) if len(verts) > 1 else np.zeros((0, 2, 3), dtype=np.float32)
    return MeshData(vertices=verts, normals=np.zeros_like(verts), triangles=np.zeros((0, 3), dtype=np.int32), edges=edges)


def create_helix_mesh(base_center: tuple[float, float, float] = (0.0, 0.0, 0.0),
                      radius_base: float = 10.0, radius_top: float = 10.0,
                      height: float = 30.0, turns: float = 3.0,
                      seg_per_turn: int = 36) -> MeshData:
    """AutoCAD HELIX: 3D spiral curve."""
    n_pts = max(8, int(max(0.5, turns) * seg_per_turn)) + 1
    t_vals = np.linspace(0.0, 1.0, n_pts)
    pts = []
    for t in t_vals:
        z = base_center[2] + t * height
        r = radius_base + t * (radius_top - radius_base)
        theta = t * turns * 2.0 * np.pi
        x = base_center[0] + r * np.cos(theta)
        y = base_center[1] + r * np.sin(theta)
        pts.append([x, y, z])
    verts = np.array(pts, dtype=np.float32)
    edges = np.stack([verts[:-1], verts[1:]], axis=1) if len(verts) > 1 else np.zeros((0, 2, 3), dtype=np.float32)
    return MeshData(vertices=verts, normals=np.zeros_like(verts), triangles=np.zeros((0, 3), dtype=np.int32), edges=edges)


def create_mline_mesh(vertices: list[np.ndarray | tuple], offsets: list[float] = [-5.0, 5.0]) -> MeshData:
    """AutoCAD MLINE: Multiline with parallel offset lines."""
    pts = np.array(vertices, dtype=np.float32)
    n = len(pts)
    if n < 2:
        return create_point_mesh()
    all_edges = []
    all_verts = []
    for off in offsets:
        line_pts = []
        for i in range(n):
            if i == 0:
                dir_v = pts[1] - pts[0]
            elif i == n - 1:
                dir_v = pts[-1] - pts[-2]
            else:
                dir_v = pts[i + 1] - pts[i - 1]
            dir_v = dir_v[:2]
            norm_v = float(np.linalg.norm(dir_v))
            perp = np.array([-dir_v[1], dir_v[0]], dtype=np.float32) / norm_v if norm_v > 1e-6 else np.array([0, 1], dtype=np.float32)
            offset_xy = pts[i][:2] + perp * off
            z = pts[i][2] if len(pts[i]) > 2 else 0.0
            line_pts.append([offset_xy[0], offset_xy[1], z])
        lp = np.array(line_pts, dtype=np.float32)
        all_verts.append(lp)
        edges = np.stack([lp[:-1], lp[1:]], axis=1)
        all_edges.append(edges)
    comb_edges = np.concatenate(all_edges, axis=0) if all_edges else np.zeros((0, 2, 3), dtype=np.float32)
    comb_verts = np.concatenate(all_verts, axis=0) if all_verts else np.zeros((0, 3), dtype=np.float32)
    return MeshData(vertices=comb_verts, normals=np.zeros_like(comb_verts), triangles=np.zeros((0, 3), dtype=np.int32), edges=comb_edges)


def create_solid2d_mesh(points: list[np.ndarray | tuple]) -> MeshData:
    """AutoCAD SOLID / TRACE: 2D filled quad or triangle (indices 0, 1, 3, 2 for quad)."""
    pts = np.array(points, dtype=np.float32)
    n = len(pts)
    if n < 3:
        return create_point_mesh()
    if n == 3:
        tris = np.array([[0, 1, 2]], dtype=np.int32)
        edges = np.array([[pts[0], pts[1]], [pts[1], pts[2]], [pts[2], pts[0]]], dtype=np.float32)
    else:
        # Quad ordering in AutoCAD SOLID is 0, 1, 3, 2
        tris = np.array([[0, 1, 3], [1, 2, 3]], dtype=np.int32)
        edges = np.array([[pts[0], pts[1]], [pts[1], pts[3]], [pts[3], pts[2]], [pts[2], pts[0]]], dtype=np.float32)
    return MeshData(vertices=pts, normals=np.zeros_like(pts), triangles=tris, edges=edges)


def create_hatch_mesh(boundary_points: list[np.ndarray | tuple], pattern: str = "SOLID",
                      scale: float = 1.0, angle_deg: float = 45.0) -> MeshData:
    """AutoCAD HATCH: 2D boundary polygon triangulation and hatch pattern lines."""
    pts = np.array(boundary_points, dtype=np.float32)
    n = len(pts)
    if n < 3:
        return create_point_mesh()

    # Ear-clipping triangulation for fill
    indices = list(range(n))
    tris = []
    # Fan fallback
    for i in range(1, n - 1):
        tris.append([0, i, i + 1])
    triangles = np.array(tris, dtype=np.int32)

    # Perimeter edges
    edges = [np.array([pts[i], pts[(i + 1) % n]], dtype=np.float32) for i in range(n)]

    # If pattern is not solid, add diagonal hatch stripes
    if pattern.upper() != "SOLID":
        bb_min = np.min(pts[:, :2], axis=0)
        bb_max = np.max(pts[:, :2], axis=0)
        diag = float(np.linalg.norm(bb_max - bb_min))
        step = max(1.0, 5.0 * scale)
        rad = np.radians(angle_deg)
        dir_vec = np.array([np.cos(rad), np.sin(rad)], dtype=np.float32)
        perp_vec = np.array([-np.sin(rad), np.cos(rad)], dtype=np.float32)
        center = (bb_min + bb_max) * 0.5
        n_lines = int(diag / step) + 1
        z = pts[0][2] if len(pts[0]) > 2 else 0.0
        for i in range(-n_lines, n_lines + 1):
            mid = center + perp_vec * (i * step)
            p_start = mid - dir_vec * (diag * 0.5)
            p_end = mid + dir_vec * (diag * 0.5)
            edges.append(np.array([[p_start[0], p_start[1], z], [p_end[0], p_end[1], z]], dtype=np.float32))

    edges_arr = np.array(edges, dtype=np.float32) if edges else np.zeros((0, 2, 3), dtype=np.float32)
    return MeshData(vertices=pts, normals=np.zeros_like(pts), triangles=triangles, edges=edges_arr)


def create_wipeout_mesh(boundary_points: list[np.ndarray | tuple]) -> MeshData:
    """AutoCAD WIPEOUT: Background masking polygon."""
    return create_hatch_mesh(boundary_points, pattern="SOLID")


def create_leader_mesh(points: list[np.ndarray | tuple], arrow_size: float = 3.0) -> MeshData:
    """AutoCAD LEADER: Leader segments with arrow head at points[0]."""
    pts = np.array(points, dtype=np.float32)
    if len(pts) < 2:
        return create_point_mesh()
    edges = [np.array([pts[i], pts[i + 1]], dtype=np.float32) for i in range(len(pts) - 1)]

    # Arrow head at p0 pointing towards p0 from p1
    p0, p1 = pts[0], pts[1]
    dir_v = p0[:2] - p1[:2]
    norm_v = float(np.linalg.norm(dir_v))
    if norm_v > 1e-6:
        u = dir_v / norm_v
        perp = np.array([-u[1], u[0]], dtype=np.float32)
        s = float(arrow_size)
        base = p0[:2] - u * s
        left = base + perp * (s * 0.35)
        right = base - perp * (s * 0.35)
        z = p0[2]
        edges.append(np.array([[p0[0], p0[1], z], [left[0], left[1], z]], dtype=np.float32))
        edges.append(np.array([[left[0], left[1], z], [right[0], right[1], z]], dtype=np.float32))
        edges.append(np.array([[right[0], right[1], z], [p0[0], p0[1], z]], dtype=np.float32))

    return MeshData(vertices=pts, normals=np.zeros_like(pts), triangles=np.zeros((0, 3), dtype=np.int32), edges=np.array(edges, dtype=np.float32))


def create_dimension_mesh(p1: np.ndarray | tuple, p2: np.ndarray | tuple,
                          dim_line_pt: np.ndarray | tuple) -> MeshData:
    """AutoCAD DIMENSION: Aligned/Linear dimension lines with extension witnesses."""
    p1 = np.array(p1, dtype=np.float32)
    p2 = np.array(p2, dtype=np.float32)
    dp = np.array(dim_line_pt, dtype=np.float32)

    v = p2 - p1
    norm_v = float(np.linalg.norm(v[:2]))
    if norm_v < 1e-6:
        return create_point_mesh()

    u = v[:2] / norm_v
    perp = np.array([-u[1], u[0]], dtype=np.float32)
    # Offset of dimension line along perp
    h = float(np.dot(dp[:2] - p1[:2], perp))

    w1 = p1 + np.array([perp[0] * h, perp[1] * h, 0.0], dtype=np.float32)
    w2 = p2 + np.array([perp[0] * h, perp[1] * h, 0.0], dtype=np.float32)

    edges = [
        np.array([p1, w1 + np.array([perp[0] * 2.0, perp[1] * 2.0, 0.0], dtype=np.float32)], dtype=np.float32),
        np.array([p2, w2 + np.array([perp[0] * 2.0, perp[1] * 2.0, 0.0], dtype=np.float32)], dtype=np.float32),
        np.array([w1, w2], dtype=np.float32)
    ]
    verts = np.array([p1, p2, w1, w2], dtype=np.float32)
    return MeshData(vertices=verts, normals=np.zeros_like(verts), triangles=np.zeros((0, 3), dtype=np.int32), edges=np.array(edges, dtype=np.float32))


def create_viewport_entity_mesh(center: tuple[float, float, float] = (0.0, 0.0, 0.0),
                                width: float = 100.0, height: float = 60.0) -> MeshData:
    """AutoCAD VIEWPORT (Paper Space): Border frame and diagonal cross."""
    c = np.array(center, dtype=np.float32)
    w2, h2 = float(width) * 0.5, float(height) * 0.5
    p0 = c + np.array([-w2, -h2, 0.0], dtype=np.float32)
    p1 = c + np.array([w2, -h2, 0.0], dtype=np.float32)
    p2 = c + np.array([w2, h2, 0.0], dtype=np.float32)
    p3 = c + np.array([-w2, h2, 0.0], dtype=np.float32)
    edges = np.array([
        [p0, p1], [p1, p2], [p2, p3], [p3, p0],
        [p0, p2], [p1, p3]
    ], dtype=np.float32)
    verts = np.array([p0, p1, p2, p3], dtype=np.float32)
    return MeshData(vertices=verts, normals=np.zeros_like(verts), triangles=np.zeros((0, 3), dtype=np.int32), edges=edges)


def create_image_mesh(position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                      u_vector: tuple[float, float, float] = (100.0, 0.0, 0.0),
                      v_vector: tuple[float, float, float] = (0.0, 100.0, 0.0)) -> MeshData:
    """AutoCAD IMAGE: Raster image boundary quad."""
    p0 = np.array(position, dtype=np.float32)
    u = np.array(u_vector, dtype=np.float32)
    v = np.array(v_vector, dtype=np.float32)
    p1 = p0 + u
    p2 = p0 + u + v
    p3 = p0 + v
    verts = np.array([p0, p1, p2, p3], dtype=np.float32)
    tris = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int32)
    edges = np.array([[p0, p1], [p1, p2], [p2, p3], [p3, p0]], dtype=np.float32)
    return MeshData(vertices=verts, normals=np.zeros_like(verts), triangles=tris, edges=edges)
