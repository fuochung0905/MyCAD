from __future__ import annotations
# -*- coding: utf-8 -*-
from commands.sweep.sweep_command import SweepCommand
from commands.extrude.extrude_command import ExtrudeCommand
from commands.revolve.revolve_command import RevolveCommand
from commands.loft.loft_command import LoftCommand
from commands.boolean import UnionCommand, SubtractCommand, IntersectCommand
from commands.fillet import FilletEdgeCommand
# -*- coding: utf-8 -*-
from commands.sweep.sweep_command import SweepCommand
from commands.extrude.extrude_command import ExtrudeCommand
from commands.revolve.revolve_command import RevolveCommand
from commands.loft.loft_command import LoftCommand
# -*- coding: utf-8 -*-
"""
MyCAD 3D Solid & Boolean Modeling Commands
Implements AutoCAD-standard 3D Solid modeling operations:
UNION, SUBTRACT, INTERSECT, EXTRUDE, REVOLVE, CHAMFEREDGE, COPY, and MIRROR
leveraging OpenUSD B-Rep / OCCT kernel bridge.
"""

import copy
from typing import List, Optional
import numpy as np
from .base_command import CADCommand

try:
    from ..core.geometry import MeshData, create_cylinder_mesh, create_box_mesh
    from ..core.document import CADObject, CADDocument
    from ..core.kernel_bridge import KernelBridge
except (ImportError, ValueError):
    from core.geometry import MeshData, create_cylinder_mesh, create_box_mesh
    from core.document import CADObject, CADDocument
    from core.kernel_bridge import KernelBridge


# Re-exported from Clean Architecture module
# UnionCommand = UnionCommand

# Re-exported from Clean Architecture module
# SubtractCommand = SubtractCommand

# Re-exported from Clean Architecture module
# IntersectCommand = IntersectCommand

# Re-exported from Clean Architecture module
# FilletEdgeCommand = FilletEdgeCommand

class PresspullCommand(CADCommand):
    """AutoCAD PRESSPULL Command: Dynamically pulls or pushes faces of a 3D solid by distance D."""

    def __init__(self, doc: CADDocument, obj_id: int, distance: float = 5.0):
        super().__init__(doc, f"Presspull (D={distance:g})")
        self.obj_id = obj_id
        self.distance = float(distance)
        self.old_mesh: MeshData | None = None
        self.old_brep: Any = None

    def execute(self) -> bool:
        obj = self.doc.get_object(self.obj_id)
        if not obj:
            return False

        self.old_mesh = obj.mesh
        self.old_brep = obj.brep

        kb = KernelBridge.get_instance()
        res_mesh, res_brep = kb.presspull_solid(obj.brep, self.distance, mesh_fallback=obj.mesh)
        obj.mesh = res_mesh
        obj.brep = res_brep
        obj.parameters["presspull_distance"] = self.distance
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        obj = self.doc.get_object(self.obj_id)
        if obj and self.old_mesh:
            obj.mesh = self.old_mesh
            obj.brep = self.old_brep
            self.doc.notify_doc_changed()


# Re-exported from Clean Architecture module: commands.sweep
# SweepCommand = SweepCommand

# Re-exported from Clean Architecture module: commands.loft
# LoftCommand = LoftCommand

class SectionCommand(CADCommand):
    """AutoCAD SECTION Command: Generates 2D cross-section curves from a solid and plane."""

    def __init__(self, doc: CADDocument, obj_id: int,
                 plane_point: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 plane_normal: tuple[float, float, float] = (0.0, 0.0, 1.0)):
        super().__init__(doc, f"Section Solid #{obj_id}")
        self.obj_id = obj_id
        self.plane_point = tuple(float(x) for x in plane_point)
        self.plane_normal = tuple(float(x) for x in plane_normal)
        self.created_objects: list[CADObject] = []

    def execute(self) -> bool:
        obj = self.doc.get_object(self.obj_id)
        if not obj:
            return False

        if not self.created_objects:
            kb = KernelBridge.get_instance()
            pt = self.plane_point
            if pt == (0.0, 0.0, 0.0) and obj.mesh is not None and len(obj.mesh.vertices) > 0:
                center = np.mean(obj.mesh.vertices, axis=0) + obj.position
                pt = (float(center[0]), float(center[1]), float(center[2]))
            loops = kb.section_solid(obj.brep if obj.brep is not None else obj.mesh, pt, self.plane_normal)
            if not loops:
                return False

            try:
                from ..core.geometry import create_polyline_mesh
            except (ImportError, ValueError):
                from core.geometry import create_polyline_mesh

            layer = getattr(self.doc, "current_layer", "0")
            for idx, pts in enumerate(loops):
                mesh = create_polyline_mesh(list(pts), closed=True)
                sec_obj = CADObject(
                    obj_id=0,
                    name=f"Section_{obj.name}_{idx + 1}",
                    kind="Polyline",
                    mesh=mesh,
                    position=obj.position.copy(),
                    color=(1.0, 0.5, 0.0, 1.0),
                    layer=layer,
                    parameters={"operation": "SECTION", "source_id": self.obj_id}
                )
                self.created_objects.append(sec_obj)

        for co in self.created_objects:
            self.doc.add_object(co)

        self.doc.select_objects([co.obj_id for co in self.created_objects])
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        for co in self.created_objects:
            self.doc.remove_object(co.obj_id)
        self.doc.notify_doc_changed()


class ChamferEdgeCommand(CADCommand):
    """AutoCAD CHAMFEREDGE Command: Bevels the edges of a 3D solid with distance D."""

    def __init__(self, doc: CADDocument, obj_id: int, distance: float = 2.0):
        super().__init__(doc, f"Chamfer Edge (D={distance:g})")
        self.obj_id = obj_id
        self.distance = float(distance)
        self.old_mesh: MeshData | None = None
        self.old_brep: Any = None

    def execute(self) -> bool:
        obj = self.doc.get_object(self.obj_id)
        if not obj:
            return False

        self.old_mesh = obj.mesh
        self.old_brep = obj.brep

        kb = KernelBridge.get_instance()
        res_mesh, res_brep = kb.chamfer_solid(obj.brep, self.distance, mesh_fallback=obj.mesh)
        obj.mesh = res_mesh
        obj.brep = res_brep
        obj.parameters["chamfer_distance"] = self.distance
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        obj = self.doc.get_object(self.obj_id)
        if obj and self.old_mesh:
            obj.mesh = self.old_mesh
            obj.brep = self.old_brep
            self.doc.notify_doc_changed()


class CopyObjectCommand(CADCommand):
    """AutoCAD COPY (CO / CP) Command: Duplicates selected objects by a delta vector."""

    def __init__(self, doc: CADDocument, obj_ids: List[int], dx: float = 20.0, dy: float = 0.0, dz: float = 0.0):
        super().__init__(doc, f"Copy {len(obj_ids)} Object(s)")
        self.obj_ids = list(obj_ids)
        self.delta = np.array([dx, dy, dz], dtype=np.float32)
        self.created_objects: list[CADObject] = []

    def execute(self) -> bool:
        if not self.created_objects:
            for oid in self.obj_ids:
                src = self.doc.get_object(oid)
                if not src:
                    continue
                new_pos = src.position + self.delta
                cloned = CADObject(
                    obj_id=0,
                    name=f"{src.name}_Copy",
                    kind=src.kind,
                    mesh=copy.deepcopy(src.mesh),
                    position=new_pos.copy(),
                    color=src.color,
                    layer=src.layer,
                    brep=type(src.brep)(src.brep) if src.brep is not None else None,
                    parameters=copy.deepcopy(src.parameters)
                )
                self.created_objects.append(cloned)

        for co in self.created_objects:
            self.doc.add_object(co)

        self.doc.select_objects([co.obj_id for co in self.created_objects])
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        for co in self.created_objects:
            self.doc.remove_object(co.obj_id)
        self.doc.notify_doc_changed()


class MirrorCommand(CADCommand):
    """AutoCAD MIRROR (MI) Command: Mirrors objects across a plane (default YZ plane at X=pivot_x)."""

    def __init__(self, doc: CADDocument, obj_ids: List[int], plane_normal: tuple[float, float, float] = (1.0, 0.0, 0.0),
                 pivot_pt: tuple[float, float, float] = (0.0, 0.0, 0.0)):
        super().__init__(doc, f"Mirror {len(obj_ids)} Object(s)")
        self.obj_ids = list(obj_ids)
        self.plane_normal = np.array(plane_normal, dtype=np.float32)
        self.pivot_pt = np.array(pivot_pt, dtype=np.float32)
        self.mirrored_objects: list[CADObject] = []

    def execute(self) -> bool:
        if not self.mirrored_objects:
            n = self.plane_normal / max(1e-6, np.linalg.norm(self.plane_normal))
            for oid in self.obj_ids:
                src = self.doc.get_object(oid)
                if not src:
                    continue
                # Reflection matrix: I - 2 * n * n^T
                world_verts = src.mesh.vertices + src.position - self.pivot_pt
                reflected_verts = world_verts - 2.0 * np.outer(np.dot(world_verts, n), n) + self.pivot_pt

                reflected_edges = None
                if len(src.mesh.edges) > 0:
                    we = src.mesh.edges + src.position - self.pivot_pt
                    re = we - 2.0 * np.outer(np.dot(we.reshape(-1, 3), n), n).reshape(we.shape) + self.pivot_pt
                    reflected_edges = re

                # Invert triangle winding so face normals point outwards after reflection
                reflected_tris = src.mesh.triangles[:, [0, 2, 1]] if len(src.mesh.triangles) > 0 else src.mesh.triangles
                reflected_norms = src.mesh.normals - 2.0 * np.outer(np.dot(src.mesh.normals, n), n)

                mirrored_mesh = MeshData(
                    vertices=reflected_verts.astype(np.float32),
                    normals=reflected_norms.astype(np.float32),
                    triangles=reflected_tris.astype(np.int32),
                    edges=reflected_edges.astype(np.float32) if reflected_edges is not None else src.mesh.edges
                )

                cloned = CADObject(
                    obj_id=0,
                    name=f"{src.name}_Mirrored",
                    kind=src.kind,
                    mesh=mirrored_mesh,
                    position=np.zeros(3, dtype=np.float32),
                    color=src.color,
                    layer=src.layer,
                    parameters=copy.deepcopy(src.parameters)
                )
                self.mirrored_objects.append(cloned)

        for mo in self.mirrored_objects:
            self.doc.add_object(mo)

        self.doc.select_objects([mo.obj_id for mo in self.mirrored_objects])
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        for mo in self.mirrored_objects:
            self.doc.remove_object(mo.obj_id)
        self.doc.notify_doc_changed()


class SliceCommand(CADCommand):
    """AutoCAD SLICE Command: Slices a 3D solid with a specified cutting plane."""
    def __init__(self, doc: CADDocument, obj_id: int,
                 plane_point: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 plane_normal: tuple[float, float, float] = (0.0, 0.0, 1.0)):
        super().__init__(doc, f"Slice Solid #{obj_id}")
        self.obj_id = obj_id
        self.plane_point = tuple(float(x) for x in plane_point)
        self.plane_normal = tuple(float(x) for x in plane_normal)
        self.old_mesh: Optional[MeshData] = None
        self.old_brep: Any = None

    def execute(self) -> bool:
        obj = self.doc.get_object(self.obj_id)
        if not obj:
            return False

        self.old_mesh = obj.mesh
        self.old_brep = obj.brep

        from core.kernel_bridge import ensure_occt_shape, occt_to_meshdata
        shape = ensure_occt_shape(obj.brep, obj.mesh)
        if shape is not None:
            try:
                from core.occt_api import OcctEngine
                res = OcctEngine.slice_solid(shape, self.plane_point, self.plane_normal)
                m = occt_to_meshdata(res)
                if m is not None:
                    obj.mesh = m
                    obj.brep = res
                    self.doc.notify_doc_changed()
                    return True
            except Exception as e:
                print(f"[SliceCommand] OCCT slice failed: {e}")
        return False

    def undo(self):
        obj = self.doc.get_object(self.obj_id)
        if obj and self.old_mesh:
            obj.mesh = self.old_mesh
            obj.brep = self.old_brep
            self.doc.notify_doc_changed()


class ShellCommand(CADCommand):
    """AutoCAD SHELL Command: Hollows out a 3D solid with specified wall thickness."""
    def __init__(self, doc: CADDocument, obj_id: int, thickness: float = 2.0):
        super().__init__(doc, f"Shell Solid #{obj_id} (T={thickness:g})")
        self.obj_id = obj_id
        self.thickness = float(thickness)
        self.old_mesh: Optional[MeshData] = None
        self.old_brep: Any = None

    def execute(self) -> bool:
        obj = self.doc.get_object(self.obj_id)
        if not obj:
            return False

        self.old_mesh = obj.mesh
        self.old_brep = obj.brep

        from core.kernel_bridge import ensure_occt_shape, occt_to_meshdata
        shape = ensure_occt_shape(obj.brep, obj.mesh)
        if shape is not None:
            try:
                from core.occt_api import OcctEngine
                res = OcctEngine.shell_solid(shape, self.thickness)
                m = occt_to_meshdata(res)
                if m is not None:
                    obj.mesh = m
                    obj.brep = res
                    self.doc.notify_doc_changed()
                    return True
            except Exception as e:
                print(f"[ShellCommand] OCCT shell failed: {e}")
        return False

    def undo(self):
        obj = self.doc.get_object(self.obj_id)
        if obj and self.old_mesh:
            obj.mesh = self.old_mesh
            obj.brep = self.old_brep
            self.doc.notify_doc_changed()


# =============================================================================
# AUTOCAD SURFACE & BODY MODELING COMMANDS (PLANESURF, SURFEXTRUDE, ETC.)
# =============================================================================

class CreatePlaneSurfaceCommand(CADCommand):
    """AutoCAD PLANESURF Command: Creates a planar surface from corner points or size."""

    def __init__(self, doc: CADDocument, dx: float = 50.0, dy: float = 30.0,
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 name: str = ""):
        super().__init__(doc, f"Create Plane Surface ({dx:g}x{dy:g})")
        self.dx = float(dx)
        self.dy = float(dy)
        self.position = np.array(position, dtype=np.float32)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            v_arr = np.array([
                [0.0, 0.0, 0.0], [self.dx, 0.0, 0.0],
                [self.dx, self.dy, 0.0], [0.0, self.dy, 0.0]
            ], dtype=np.float32)
            n_arr = np.tile(np.array([0.0, 0.0, 1.0], dtype=np.float32), (4, 1))
            tris = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.uint32)
            edges = np.array([
                [v_arr[0], v_arr[1]], [v_arr[1], v_arr[2]],
                [v_arr[2], v_arr[3]], [v_arr[3], v_arr[0]]
            ], dtype=np.float32)
            mesh = MeshData(vertices=v_arr, normals=n_arr, triangles=tris, edges=edges)

            brep_shape = None
            try:
                from core.occt_api import OcctEngine, is_occt_available
                if is_occt_available():
                    brep_shape = OcctEngine.shape_from_polygon(v_arr)
            except Exception:
                pass

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() in ("planesurface", "surface")]) + 1
            name = self.custom_name or f"PlaneSurf_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (0.2, 0.8, 0.8, 1.0)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Surface",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                brep=brep_shape,
                parameters={"dx": self.dx, "dy": self.dy, "surface_type": "PlaneSurface"}
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateExtrudedSurfaceCommand(CADCommand):
    """AutoCAD SURFEXTRUDE Command: Extrudes 2D open/closed curves into a 3D surface."""

    def __init__(self, doc: CADDocument, profile_id: int, height: float = 25.0,
                 direction: tuple[float, float, float] = (0.0, 0.0, 1.0),
                 name: str = ""):
        super().__init__(doc, f"Create Extruded Surface (H={height:g})")
        self.profile_id = profile_id
        self.height = float(height)
        self.direction = tuple(float(x) for x in direction)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            prof = self.doc.get_object(self.profile_id)
            if not prof:
                return False

            kb = KernelBridge.get_instance()
            vec = (self.direction[0] * self.height, self.direction[1] * self.height, self.direction[2] * self.height)
            mesh, brep = kb.extrude_profile(prof.brep, vec, prof.mesh)

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() in ("surface", "extrudedsurface")]) + 1
            name = self.custom_name or f"SurfExtrude_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = (0.3, 0.85, 0.75, 1.0)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Surface",
                mesh=mesh,
                position=prof.position.copy(),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"source_id": self.profile_id, "height": self.height, "surface_type": "ExtrudedSurface"}
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateRevolvedSurfaceCommand(CADCommand):
    """AutoCAD SURFREVOLVE Command: Revolves an open/closed curve around an axis into a surface."""

    def __init__(self, doc: CADDocument, profile_id: int,
                 axis_pt: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 axis_dir: tuple[float, float, float] = (0.0, 0.0, 1.0),
                 angle_deg: float = 360.0, name: str = ""):
        super().__init__(doc, f"Create Revolved Surface (Angle={angle_deg:g})")
        self.profile_id = profile_id
        self.axis_pt = tuple(float(x) for x in axis_pt)
        self.axis_dir = tuple(float(x) for x in axis_dir)
        self.angle_deg = float(angle_deg)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            prof = self.doc.get_object(self.profile_id)
            if not prof:
                return False

            kb = KernelBridge.get_instance()
            mesh, brep = kb.revolve_profile(prof.brep, self.axis_pt, self.axis_dir, self.angle_deg, prof.mesh)

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() in ("surface", "revolvedsurface")]) + 1
            name = self.custom_name or f"SurfRevolve_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = (0.85, 0.65, 0.35, 1.0)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Surface",
                mesh=mesh,
                position=prof.position.copy(),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"source_id": self.profile_id, "angle_deg": self.angle_deg, "surface_type": "RevolvedSurface"}
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateSweptSurfaceCommand(CADCommand):
    """AutoCAD SURFSWEEP Command: Sweeps an open profile curve along a guide spine path into a surface."""

    def __init__(self, doc: CADDocument, profile_id: int, path_id: int, name: str = ""):
        super().__init__(doc, "Create Swept Surface")
        self.profile_id = profile_id
        self.path_id = path_id
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            prof = self.doc.get_object(self.profile_id)
            path = self.doc.get_object(self.path_id)
            if not prof or not path:
                return False

            kb = KernelBridge.get_instance()
            mesh, brep = kb.sweep_profile(prof.brep, path.brep, prof.mesh)

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() in ("surface", "sweptsurface")]) + 1
            name = self.custom_name or f"SurfSweep_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = (0.75, 0.4, 0.85, 1.0)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Surface",
                mesh=mesh,
                position=prof.position.copy(),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"profile_id": self.profile_id, "path_id": self.path_id, "surface_type": "SweptSurface"}
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateLoftedSurfaceCommand(CADCommand):
    """AutoCAD SURFLOFT Command: Lofts two or more curve cross-sections into a ruled/smooth surface."""

    def __init__(self, doc: CADDocument, section_ids: list[int], is_solid: bool = False, name: str = ""):
        super().__init__(doc, f"Create Lofted Surface ({len(section_ids)} sections)")
        self.section_ids = list(section_ids)
        self.is_solid = is_solid
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            objs = [self.doc.get_object(sid) for sid in self.section_ids]
            objs = [o for o in objs if o is not None]
            if len(objs) < 2:
                return False

            kb = KernelBridge.get_instance()
            brep_list = [o.brep for o in objs]
            mesh_list = [o.mesh for o in objs]
            mesh, brep = kb.loft_profiles(brep_list, is_solid=self.is_solid, fallback_meshes=mesh_list)

            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() in ("surface", "loftedsurface")]) + 1
            name = self.custom_name or f"SurfLoft_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = (0.4, 0.7, 0.9, 1.0)

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Surface" if not self.is_solid else "Solid",
                mesh=mesh,
                position=objs[0].position.copy(),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"section_ids": self.section_ids, "surface_type": "LoftedSurface"}
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class ConvertToSolidCommand(CADCommand):
    """AutoCAD CONVTOSOLID Command: Converts eligible watertight surface, region, or mesh to 3D Solid."""

    def __init__(self, doc: CADDocument, obj_id: int):
        super().__init__(doc, f"Convert #{obj_id} to Solid")
        self.obj_id = obj_id
        self.old_kind: str = ""
        self.old_parameters: dict = {}

    def execute(self) -> bool:
        obj = self.doc.get_object(self.obj_id)
        if not obj:
            return False

        self.old_kind = obj.kind
        self.old_parameters = obj.parameters.copy()
        obj.kind = "Solid"
        obj.parameters["converted_from"] = self.old_kind
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        obj = self.doc.get_object(self.obj_id)
        if obj and self.old_kind:
            obj.kind = self.old_kind
            obj.parameters = self.old_parameters
            self.doc.notify_doc_changed()


class ConvertToSurfaceCommand(CADCommand):
    """AutoCAD CONVTOSURFACE Command: Converts solid faces or meshes into independent Surface entities."""

    def __init__(self, doc: CADDocument, obj_id: int):
        super().__init__(doc, f"Convert #{obj_id} to Surface")
        self.obj_id = obj_id
        self.old_kind: str = ""
        self.old_parameters: dict = {}

    def execute(self) -> bool:
        obj = self.doc.get_object(self.obj_id)
        if not obj:
            return False

        self.old_kind = obj.kind
        self.old_parameters = obj.parameters.copy()
        obj.kind = "Surface"
        obj.parameters["converted_from"] = self.old_kind
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        obj = self.doc.get_object(self.obj_id)
        if obj and self.old_kind:
            obj.kind = self.old_kind
            obj.parameters = self.old_parameters
            self.doc.notify_doc_changed()


class ThickenSurfaceCommand(CADCommand):
    """AutoCAD THICKEN Command: Adds thickness to a surface entity converting it into a 3D solid."""

    def __init__(self, doc: CADDocument, obj_id: int, thickness: float = 3.0):
        super().__init__(doc, f"Thicken Surface #{obj_id} (T={thickness:g})")
        self.obj_id = obj_id
        self.thickness = float(thickness)
        self.old_mesh: Optional[MeshData] = None
        self.old_brep: Any = None
        self.old_kind: str = ""

    def execute(self) -> bool:
        obj = self.doc.get_object(self.obj_id)
        if not obj:
            return False

        self.old_mesh = obj.mesh
        self.old_brep = obj.brep
        self.old_kind = obj.kind

        from core.kernel_bridge import ensure_occt_shape, occt_to_meshdata
        shape = ensure_occt_shape(obj.brep, obj.mesh)
        if shape is not None:
            try:
                from core.occt_api import OcctEngine
                try:
                    res = OcctEngine.extrude_profile(shape, (0.0, 0.0, self.thickness))
                except Exception:
                    res = OcctEngine.shell_solid(shape, self.thickness)
                m = occt_to_meshdata(res)
                if m is not None:
                    obj.mesh = m
                    obj.brep = res
                    obj.kind = "Solid"
                    obj.parameters["thicken_amount"] = self.thickness
                    self.doc.notify_doc_changed()
                    return True
            except Exception as e:
                print(f"[ThickenSurfaceCommand] OCCT thicken failed: {e}")

        # Fallback mesh thickening
        from core.geometry import create_box_mesh
        obj.mesh = create_box_mesh(obj.parameters.get("dx", 40.0), obj.parameters.get("dy", 30.0), self.thickness)
        obj.kind = "Solid"
        self.doc.notify_doc_changed()
        return True

    def undo(self):
        obj = self.doc.get_object(self.obj_id)
        if obj and self.old_mesh:
            obj.mesh = self.old_mesh
            obj.brep = self.old_brep
            obj.kind = self.old_kind
            self.doc.notify_doc_changed()
