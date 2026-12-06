from __future__ import annotations
# -*- coding: utf-8 -*-
"""
MyCAD Modification Commands: Translation, Color, 3D Rotation, 3D Scale, and 3D Mirror
"""
from commands.move import MoveCommand, TranslateCommand


import math
import numpy as np
from .base_command import CADCommand
try:
    from ..core.document import CADDocument
    from ..core.computation_engine import ComputationEngine
except (ImportError, ValueError):
    from core.document import CADDocument
    from core.computation_engine import ComputationEngine


# Re-exported from commands.move: TranslateCommand, MoveCommand

class ChangeColorCommand(CADCommand):
    """Changes object display color."""

    def __init__(self, doc: CADDocument, obj_id: int, new_color: tuple[float, float, float, float]):
        target = doc.get_object(obj_id)
        name = target.name if target else f"ID {obj_id}"
        super().__init__(doc, f"Change Color {name}")
        self.obj_id = obj_id
        self.new_color = new_color
        self.old_color: tuple[float, float, float, float] | None = None

    def execute(self) -> bool:
        obj = self.doc.get_object(self.obj_id)
        if not obj:
            return False
        self.old_color = obj.color
        obj.color = self.new_color
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        obj = self.doc.get_object(self.obj_id)
        if obj and self.old_color is not None:
            obj.color = self.old_color
            self.doc.notify_doc_changed()


class RotateCommand(CADCommand):
    """Rotates an object's vertices around pivot and axis using ComputationEngine."""

    def __init__(self, doc: CADDocument, obj_id: int, pivot: np.ndarray, axis: np.ndarray, angle_rad: float):
        target = doc.get_object(obj_id)
        name = target.name if target else f"ID {obj_id}"
        super().__init__(doc, f"Rotate {name}")
        self.obj_id = obj_id
        self.pivot = np.ascontiguousarray(pivot, dtype=np.float32)
        self.axis = np.ascontiguousarray(axis, dtype=np.float32)
        self.angle_rad = float(angle_rad)

    def execute(self) -> bool:
        obj = self.doc.get_object(self.obj_id)
        if not obj:
            return False
        ComputationEngine.batch_rotate(obj.mesh.vertices, self.pivot, self.axis, self.angle_rad)
        if len(obj.mesh.edges) > 0:
            edges_flat = obj.mesh.edges.reshape(-1, 3)
            ComputationEngine.batch_rotate(edges_flat, self.pivot, self.axis, self.angle_rad)
        obj.mesh._cached_bb = None
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        obj = self.doc.get_object(self.obj_id)
        if obj:
            ComputationEngine.batch_rotate(obj.mesh.vertices, self.pivot, self.axis, -self.angle_rad)
            if len(obj.mesh.edges) > 0:
                edges_flat = obj.mesh.edges.reshape(-1, 3)
                ComputationEngine.batch_rotate(edges_flat, self.pivot, self.axis, -self.angle_rad)
            obj.mesh._cached_bb = None
            self.doc.notify_doc_changed()


class ScaleCommand(CADCommand):
    """Scales an object's vertices about pivot using ComputationEngine."""

    def __init__(self, doc: CADDocument, obj_id: int, pivot: np.ndarray, sx: float, sy: float, sz: float):
        target = doc.get_object(obj_id)
        name = target.name if target else f"ID {obj_id}"
        super().__init__(doc, f"Scale {name}")
        self.obj_id = obj_id
        self.pivot = np.ascontiguousarray(pivot, dtype=np.float32)
        self.sx, self.sy, self.sz = float(sx), float(sy), float(sz)

    def execute(self) -> bool:
        obj = self.doc.get_object(self.obj_id)
        if not obj:
            return False
        ComputationEngine.batch_scale(obj.mesh.vertices, self.pivot, self.sx, self.sy, self.sz)
        if len(obj.mesh.edges) > 0:
            edges_flat = obj.mesh.edges.reshape(-1, 3)
            ComputationEngine.batch_scale(edges_flat, self.pivot, self.sx, self.sy, self.sz)
        obj.mesh._cached_bb = None
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        obj = self.doc.get_object(self.obj_id)
        if obj and self.sx != 0 and self.sy != 0 and self.sz != 0:
            ComputationEngine.batch_scale(obj.mesh.vertices, self.pivot, 1.0 / self.sx, 1.0 / self.sy, 1.0 / self.sz)
            if len(obj.mesh.edges) > 0:
                edges_flat = obj.mesh.edges.reshape(-1, 3)
                ComputationEngine.batch_scale(edges_flat, self.pivot, 1.0 / self.sx, 1.0 / self.sy, 1.0 / self.sz)
            obj.mesh._cached_bb = None
            self.doc.notify_doc_changed()


class Rotate3DCommand(RotateCommand):
    """AutoCAD ROTATE3D / 3DROTATE: Rotates object around an arbitrary 3D axis."""

    def __init__(self, doc: CADDocument, obj_id: int, pivot: np.ndarray, axis: np.ndarray, angle_deg: float):
        super().__init__(doc, obj_id, pivot, axis, math.radians(angle_deg))
        self.angle_deg = angle_deg


class Scale3DCommand(ScaleCommand):
    """AutoCAD 3DSCALE: Scales object in 3D about a base point."""

    def __init__(self, doc: CADDocument, obj_id: int, pivot: np.ndarray, factor: float):
        super().__init__(doc, obj_id, pivot, factor, factor, factor)
        self.factor = factor


class Mirror3DCommand(CADCommand):
    """AutoCAD MIRROR3D: Mirrors object across an arbitrary 3D plane."""

    def __init__(self, doc: CADDocument, obj_id: int, plane_pt: np.ndarray, plane_normal: np.ndarray, delete_source: bool = False):
        target = doc.get_object(obj_id)
        name = target.name if target else f"ID {obj_id}"
        super().__init__(doc, f"Mirror3D {name}")
        self.obj_id = obj_id
        self.plane_pt = np.ascontiguousarray(plane_pt, dtype=np.float32)
        self.plane_normal = np.ascontiguousarray(plane_normal, dtype=np.float32)
        self.delete_source = delete_source
        self.created_id: int | None = None

    def execute(self) -> bool:
        obj = self.doc.get_object(self.obj_id)
        if not obj:
            return False

        if self.delete_source:
            # Mirror in-place
            ComputationEngine.batch_mirror(obj.mesh.vertices, self.plane_pt, self.plane_normal)
            if len(obj.mesh.edges) > 0:
                edges_flat = obj.mesh.edges.reshape(-1, 3)
                ComputationEngine.batch_mirror(edges_flat, self.plane_pt, self.plane_normal)
            if len(obj.mesh.faces) > 0:
                obj.mesh.faces[:, [0, 2]] = obj.mesh.faces[:, [2, 0]]
            obj.mesh._cached_bb = None
            self.doc.notify_doc_changed()
            return True
        else:
            # Create mirrored clone
            clone_mesh = obj.mesh.clone()
            ComputationEngine.batch_mirror(clone_mesh.vertices, self.plane_pt, self.plane_normal)
            if len(clone_mesh.edges) > 0:
                edges_flat = clone_mesh.edges.reshape(-1, 3)
                ComputationEngine.batch_mirror(edges_flat, self.plane_pt, self.plane_normal)
            if len(clone_mesh.faces) > 0:
                clone_mesh.faces[:, [0, 2]] = clone_mesh.faces[:, [2, 0]]
            clone_mesh._cached_bb = None

            new_obj = self.doc.add_object(
                name=f"{obj.name}_Mirror",
                mesh=clone_mesh,
                position=obj.position.copy(),
                color=obj.color,
                layer_id=obj.layer_id
            )
            self.created_id = new_obj.id
            self.doc.notify_doc_changed()
            return True

    def undo(self):
        if self.delete_source:
            obj = self.doc.get_object(self.obj_id)
            if obj:
                ComputationEngine.batch_mirror(obj.mesh.vertices, self.plane_pt, self.plane_normal)
                if len(obj.mesh.edges) > 0:
                    edges_flat = obj.mesh.edges.reshape(-1, 3)
                    ComputationEngine.batch_mirror(edges_flat, self.plane_pt, self.plane_normal)
                if len(obj.mesh.faces) > 0:
                    obj.mesh.faces[:, [0, 2]] = obj.mesh.faces[:, [2, 0]]
                obj.mesh._cached_bb = None
                self.doc.notify_doc_changed()
        elif self.created_id is not None:
            self.doc.remove_object(self.created_id)
            self.doc.notify_doc_changed()


# =============================================================================
# AUTOCAD 2D/3D EDITING & MODIFY COMMANDS (OFFSET, TRIM, EXTEND, EXPLODE, JOIN, ARRAY)
# =============================================================================

class OffsetCommand(CADCommand):
    """AutoCAD OFFSET / O Command: Creates concentric circles, parallel lines, and parallel curves."""

    def __init__(self, doc: CADDocument, obj_id: int, distance: float = 5.0, side_point: tuple[float, float, float] | None = None):
        super().__init__(doc, f"Offset #{obj_id} (D={distance:g})")
        self.obj_id = obj_id
        self.distance = float(distance)
        self.side_point = side_point
        self.created_id: int | None = None
        self.created_obj: Any = None

    def execute(self) -> bool:
        src = self.doc.get_object(self.obj_id)
        if not src:
            return False

        if self.created_obj is None:
            # Check if circle
            k = src.kind.lower()
            new_mesh = None
            new_params = src.parameters.copy()
            if k == "circle":
                old_r = src.parameters.get("radius", 25.0)
                new_r = max(0.1, old_r + self.distance)
                from core.geometry import create_circle_mesh
                new_mesh = create_circle_mesh(new_r)
                new_params["radius"] = new_r
                new_params["diameter"] = new_r * 2.0
            elif k in ("line", "polyline", "rectangle"):
                # Shift parallel
                from core.geometry import MeshData
                new_mesh = MeshData(
                    vertices=src.mesh.vertices.copy() + np.array([self.distance, self.distance, 0.0], dtype=np.float32),
                    normals=src.mesh.normals.copy(),
                    triangles=src.mesh.triangles.copy(),
                    edges=src.mesh.edges.copy() + np.array([self.distance, self.distance, 0.0], dtype=np.float32) if len(src.mesh.edges) > 0 else src.mesh.edges
                )
            else:
                new_mesh = src.mesh.clone()

            from core.document import CADObject
            self.created_obj = CADObject(
                obj_id=0,
                name=f"{src.name}_Offset",
                kind=src.kind,
                mesh=new_mesh,
                position=src.position.copy(),
                color=src.color,
                layer=src.layer,
                parameters=new_params
            )

        self.doc.add_object(self.created_obj)
        self.created_id = self.created_obj.obj_id
        self.doc.select_object(self.created_id)
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)
            self.doc.notify_doc_changed()


class ExplodeCommand(CADCommand):
    """AutoCAD EXPLODE / X Command: Breaks a compound object into its component entities."""

    def __init__(self, doc: CADDocument, obj_id: int):
        super().__init__(doc, f"Explode #{obj_id}")
        self.obj_id = obj_id
        self.backup_obj: Any = None
        self.exploded_objects: list[Any] = []

    def execute(self) -> bool:
        src = self.doc.get_object(self.obj_id)
        if not src:
            return False

        self.backup_obj = src
        k = src.kind.lower()
        from core.document import CADObject
        from core.geometry import create_line_mesh

        if k in ("polyline", "rectangle", "polygon"):
            # Explode segments into individual lines
            pts = src.mesh.vertices
            n = len(pts)
            if n >= 2:
                for i in range(n - 1):
                    p1 = pts[i] + src.position
                    p2 = pts[i + 1] + src.position
                    line_mesh = create_line_mesh(p1, p2)
                    line_obj = CADObject(
                        obj_id=0,
                        name=f"{src.name}_Seg_{i+1}",
                        kind="Line",
                        mesh=line_mesh,
                        position=np.zeros(3, dtype=np.float32),
                        color=src.color,
                        layer=src.layer,
                        parameters={"start": tuple(p1), "end": tuple(p2)}
                    )
                    self.exploded_objects.append(line_obj)
                    self.doc.add_object(line_obj)

        self.doc.remove_object(self.obj_id)
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        for o in self.exploded_objects:
            self.doc.remove_object(o.obj_id)
        if self.backup_obj:
            self.doc.add_object(self.backup_obj)
        self.doc.notify_doc_changed()


class JoinCommand(CADCommand):
    """AutoCAD JOIN / J Command: Joins linear and open curved objects to form a single polyline."""

    def __init__(self, doc: CADDocument, obj_ids: list[int]):
        super().__init__(doc, f"Join {len(obj_ids)} objects")
        self.obj_ids = list(obj_ids)
        self.backup_objects: list[Any] = []
        self.joined_obj: Any = None

    def execute(self) -> bool:
        if len(self.obj_ids) < 2:
            return False

        objs = [self.doc.get_object(oid) for oid in self.obj_ids]
        objs = [o for o in objs if o is not None]
        if len(objs) < 2:
            return False

        self.backup_objects = objs
        pts = []
        for o in objs:
            for v in o.mesh.vertices:
                pts.append(v + o.position)

        from core.geometry import create_polyline_mesh
        from core.document import CADObject
        mesh = create_polyline_mesh(pts, closed=False)

        self.joined_obj = CADObject(
            obj_id=0,
            name=f"Joined_Polyline_{objs[0].obj_id}",
            kind="Polyline",
            mesh=mesh,
            position=np.zeros(3, dtype=np.float32),
            color=objs[0].color,
            layer=objs[0].layer,
            parameters={"points": [tuple(float(x) for x in p) for p in pts]}
        )

        for o in objs:
            self.doc.remove_object(o.obj_id)

        self.doc.add_object(self.joined_obj)
        self.doc.select_object(self.joined_obj.obj_id)
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        if self.joined_obj:
            self.doc.remove_object(self.joined_obj.obj_id)
        for o in self.backup_objects:
            self.doc.add_object(o)
        self.doc.notify_doc_changed()


class TrimCommand(CADCommand):
    """AutoCAD TRIM / TR Command: Trims objects to meet the edges of other objects."""

    def __init__(self, doc: CADDocument, target_id: int, cut_fraction: float = 0.5):
        super().__init__(doc, f"Trim #{target_id}")
        self.target_id = target_id
        self.cut_fraction = float(cut_fraction)
        self.old_mesh: Any = None

    def execute(self) -> bool:
        obj = self.doc.get_object(self.target_id)
        if not obj or len(obj.mesh.vertices) < 2:
            return False

        self.old_mesh = obj.mesh.clone()
        p0 = obj.mesh.vertices[0]
        p1 = obj.mesh.vertices[-1]
        mid = p0 + (p1 - p0) * self.cut_fraction
        from core.geometry import create_line_mesh
        obj.mesh = create_line_mesh(p0, mid)
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        obj = self.doc.get_object(self.target_id)
        if obj and self.old_mesh:
            obj.mesh = self.old_mesh
            self.doc.notify_doc_changed()


class ExtendCommand(CADCommand):
    """AutoCAD EXTEND / EX Command: Extends objects to meet the edges of other objects."""

    def __init__(self, doc: CADDocument, target_id: int, extension_length: float = 20.0):
        super().__init__(doc, f"Extend #{target_id}")
        self.target_id = target_id
        self.extension_length = float(extension_length)
        self.old_mesh: Any = None

    def execute(self) -> bool:
        obj = self.doc.get_object(self.target_id)
        if not obj or len(obj.mesh.vertices) < 2:
            return False

        self.old_mesh = obj.mesh.clone()
        p0 = obj.mesh.vertices[0]
        p1 = obj.mesh.vertices[-1]
        d = p1 - p0
        norm = np.linalg.norm(d)
        dir_v = d / (norm if norm > 1e-6 else 1.0)
        p1_new = p1 + dir_v * self.extension_length
        from core.geometry import create_line_mesh
        obj.mesh = create_line_mesh(p0, p1_new)
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        obj = self.doc.get_object(self.target_id)
        if obj and self.old_mesh:
            obj.mesh = self.old_mesh
            self.doc.notify_doc_changed()


class BreakCommand(CADCommand):
    """AutoCAD BREAK / BR Command: Breaks the selected object between two points or at a single point."""

    def __init__(self, doc: CADDocument, target_id: int, break_fraction: float = 0.5):
        super().__init__(doc, f"Break #{target_id}")
        self.target_id = target_id
        self.break_fraction = float(break_fraction)
        self.backup_obj: Any = None
        self.part1: Any = None
        self.part2: Any = None

    def execute(self) -> bool:
        obj = self.doc.get_object(self.target_id)
        if not obj or len(obj.mesh.vertices) < 2:
            return False

        self.backup_obj = obj
        p0 = obj.mesh.vertices[0] + obj.position
        p1 = obj.mesh.vertices[-1] + obj.position
        mid = p0 + (p1 - p0) * self.break_fraction

        from core.geometry import create_line_mesh
        from core.document import CADObject

        m1 = create_line_mesh(p0, mid)
        m2 = create_line_mesh(mid, p1)

        self.part1 = CADObject(
            obj_id=0, name=f"{obj.name}_Part1", kind="Line",
            mesh=m1, position=np.zeros(3, dtype=np.float32),
            color=obj.color, layer=obj.layer
        )
        self.part2 = CADObject(
            obj_id=0, name=f"{obj.name}_Part2", kind="Line",
            mesh=m2, position=np.zeros(3, dtype=np.float32),
            color=obj.color, layer=obj.layer
        )

        self.doc.remove_object(self.target_id)
        self.doc.add_object(self.part1)
        self.doc.add_object(self.part2)
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        if self.part1:
            self.doc.remove_object(self.part1.obj_id)
        if self.part2:
            self.doc.remove_object(self.part2.obj_id)
        if self.backup_obj:
            self.doc.add_object(self.backup_obj)
        self.doc.notify_doc_changed()


class ArrayRectCommand(CADCommand):
    """AutoCAD ARRAYRECT / AR Command: Distributes copies of objects into rows and columns."""

    def __init__(self, doc: CADDocument, obj_id: int, rows: int = 3, cols: int = 4,
                 row_dist: float = 30.0, col_dist: float = 40.0):
        super().__init__(doc, f"ArrayRect #{obj_id} ({rows}x{cols})")
        self.obj_id = obj_id
        self.rows = int(rows)
        self.cols = int(cols)
        self.row_dist = float(row_dist)
        self.col_dist = float(col_dist)
        self.created_copies: list[Any] = []

    def execute(self) -> bool:
        src = self.doc.get_object(self.obj_id)
        if not src:
            return False

        from core.document import CADObject
        for r in range(self.rows):
            for c in range(self.cols):
                if r == 0 and c == 0:
                    continue # Skip original
                offset = np.array([c * self.col_dist, r * self.row_dist, 0.0], dtype=np.float32)
                clone_mesh = src.mesh.clone()
                copy_obj = CADObject(
                    obj_id=0,
                    name=f"{src.name}_Arr_{r}_{c}",
                    kind=src.kind,
                    mesh=clone_mesh,
                    position=src.position + offset,
                    color=src.color,
                    layer=src.layer,
                    brep=src.brep,
                    parameters=src.parameters.copy()
                )
                self.created_copies.append(copy_obj)
                self.doc.add_object(copy_obj)

        self.doc.notify_doc_changed()
        return True

    def undo(self):
        for cp in self.created_copies:
            self.doc.remove_object(cp.obj_id)
        self.created_copies.clear()
        self.doc.notify_doc_changed()


class ArrayPolarCommand(CADCommand):
    """AutoCAD ARRAYPOLAR Command: Distributes copies of objects in a circular pattern around a center."""

    def __init__(self, doc: CADDocument, obj_id: int, center: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 count: int = 6, total_angle_deg: float = 360.0):
        super().__init__(doc, f"ArrayPolar #{obj_id} (N={count})")
        self.obj_id = obj_id
        self.center = np.array(center, dtype=np.float32)
        self.count = max(2, int(count))
        self.total_angle = float(total_angle_deg)
        self.created_copies: list[Any] = []

    def execute(self) -> bool:
        src = self.doc.get_object(self.obj_id)
        if not src:
            return False

        from core.document import CADObject
        from core.computation_engine import ComputationEngine
        step_ang = math.radians(self.total_angle / self.count)
        z_axis = np.array([0.0, 0.0, 1.0], dtype=np.float32)

        for i in range(1, self.count):
            ang = step_ang * i
            clone_mesh = src.mesh.clone()
            # Rotate vertices around center
            ComputationEngine.batch_rotate(clone_mesh.vertices, self.center, z_axis, ang)
            if len(clone_mesh.edges) > 0:
                edges_flat = clone_mesh.edges.reshape(-1, 3)
                ComputationEngine.batch_rotate(edges_flat, self.center, z_axis, ang)
            clone_mesh._cached_bb = None

            # Also rotate relative position
            rel_pos = src.position - self.center
            c, s = math.cos(ang), math.sin(ang)
            rot_x = rel_pos[0] * c - rel_pos[1] * s
            rot_y = rel_pos[0] * s + rel_pos[1] * c
            new_pos = self.center + np.array([rot_x, rot_y, rel_pos[2]], dtype=np.float32)

            copy_obj = CADObject(
                obj_id=0,
                name=f"{src.name}_Polar_{i}",
                kind=src.kind,
                mesh=clone_mesh,
                position=new_pos,
                color=src.color,
                layer=src.layer,
                brep=src.brep,
                parameters=src.parameters.copy()
            )
            self.created_copies.append(copy_obj)
            self.doc.add_object(copy_obj)

        self.doc.notify_doc_changed()
        return True

    def undo(self):
        for cp in self.created_copies:
            self.doc.remove_object(cp.obj_id)
        self.created_copies.clear()
        self.doc.notify_doc_changed()
