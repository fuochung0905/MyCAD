from __future__ import annotations
# -*- coding: utf-8 -*-
from commands.box.box_command import CreateBoxCommand
from commands.cylinder.cylinder_command import CreateCylinderCommand
from commands.sphere.sphere_command import CreateSphereCommand
from commands.line.line_command import CreateLineCommand
from commands.circle.circle_command import CreateCircleCommand
from commands.arc.arc_command import CreateArcCommand
# -*- coding: utf-8 -*-
"""
MyCAD Primitive Creation & Deletion Commands
Implements AutoCAD-standard primitive creation for 3D Solids (Box, Cylinder, Sphere,
Cone, Pyramid, Wedge, Torus) and 2D Drafting Entities (Line, Polyline, Circle, Arc,
Rectangle, Polygon, Ellipse, Point) with B-Rep topology (usd-brep / OCCT).
"""

import math
from typing import Optional, List
import numpy as np
from .base_command import CADCommand

try:
    from ..core.geometry import (
        MeshData, create_box_mesh, create_cylinder_mesh, create_sphere_mesh,
        create_cone_mesh, create_pyramid_mesh, create_wedge_mesh, create_torus_mesh,
        create_line_mesh, create_circle_mesh, create_arc_mesh,
        create_polyline_mesh, create_rectangle_mesh, create_polygon_mesh,
        create_ellipse_mesh, create_point_mesh
    )
    from ..core.document import CADObject, CADDocument
    from ..core.kernel_bridge import KernelBridge
except (ImportError, ValueError):
    from core.geometry import (
        MeshData, create_box_mesh, create_cylinder_mesh, create_sphere_mesh,
        create_cone_mesh, create_pyramid_mesh, create_wedge_mesh, create_torus_mesh,
        create_line_mesh, create_circle_mesh, create_arc_mesh,
        create_polyline_mesh, create_rectangle_mesh, create_polygon_mesh,
        create_ellipse_mesh, create_point_mesh
    )
    from core.document import CADObject, CADDocument
    from core.kernel_bridge import KernelBridge


# ==========================================
# 3D SOLID PRIMITIVES (AutoCAD 3DSOLID)
# ==========================================

# Re-exported from Clean Architecture module: commands.box.box_command
# CreateBoxCommand = CreateBoxCommand

# Re-exported from Clean Architecture module: commands.cylinder.cylinder_command
# CreateCylinderCommand = CreateCylinderCommand

# Re-exported from Clean Architecture module: commands.sphere.sphere_command
# CreateSphereCommand = CreateSphereCommand

class CreateConeCommand(CADCommand):
    """Command to generate a parametric 3D Cone / Frustum (AutoCAD 3DSOLID / CONE)."""

    def __init__(self, doc: CADDocument, radius_base: float = 10.0, radius_top: float = 0.0,
                 height: float = 20.0, position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 name: str = ""):
        super().__init__(doc, f"Create Cone (Rb={radius_base:g}, H={height:g})")
        self.radius_base = float(radius_base)
        self.radius_top = float(radius_top)
        self.height = float(height)
        self.position = np.array(position, dtype=np.float32)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            kb = KernelBridge.get_instance()
            mesh, brep = kb.create_cone(self.radius_base, self.radius_top, self.height)
            count = len([o for o in self.doc.get_all_objects() if o.kind == "Cone"]) + 1
            name = self.custom_name or f"Cone_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Cone",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"radius_base": self.radius_base, "radius_top": self.radius_top, "height": self.height}
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreatePyramidCommand(CADCommand):
    """Command to generate a parametric 3D Pyramid (AutoCAD 3DSOLID / PYRAMID)."""

    def __init__(self, doc: CADDocument, sides: int = 4, radius: float = 15.0,
                 height: float = 25.0, position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 name: str = ""):
        super().__init__(doc, f"Create Pyramid (Sides={sides}, H={height:g})")
        self.sides = int(sides)
        self.radius = float(radius)
        self.height = float(height)
        self.position = np.array(position, dtype=np.float32)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            kb = KernelBridge.get_instance()
            mesh, brep = kb.create_pyramid(self.sides, self.radius, self.height)
            count = len([o for o in self.doc.get_all_objects() if o.kind == "Pyramid"]) + 1
            name = self.custom_name or f"Pyramid_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Pyramid",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"sides": self.sides, "radius": self.radius, "height": self.height}
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateWedgeCommand(CADCommand):
    """Command to generate a parametric 3D Wedge (AutoCAD 3DSOLID / WEDGE)."""

    def __init__(self, doc: CADDocument, dx: float = 20.0, dy: float = 10.0, dz: float = 15.0,
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 name: str = ""):
        super().__init__(doc, f"Create Wedge ({dx:g}x{dy:g}x{dz:g})")
        self.dx = float(dx)
        self.dy = float(dy)
        self.dz = float(dz)
        self.position = np.array(position, dtype=np.float32)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            kb = KernelBridge.get_instance()
            mesh, brep = kb.create_wedge(self.dx, self.dy, self.dz)
            count = len([o for o in self.doc.get_all_objects() if o.kind == "Wedge"]) + 1
            name = self.custom_name or f"Wedge_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Wedge",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"dx": self.dx, "dy": self.dy, "dz": self.dz}
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateTorusCommand(CADCommand):
    """Command to generate a parametric 3D Torus (AutoCAD 3DSOLID / TORUS)."""

    def __init__(self, doc: CADDocument, radius_major: float = 25.0, radius_minor: float = 6.0,
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 name: str = ""):
        super().__init__(doc, f"Create Torus (R={radius_major:g}, r={radius_minor:g})")
        self.radius_major = float(radius_major)
        self.radius_minor = float(radius_minor)
        self.position = np.array(position, dtype=np.float32)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            kb = KernelBridge.get_instance()
            mesh, brep = kb.create_torus(self.radius_major, self.radius_minor)
            count = len([o for o in self.doc.get_all_objects() if o.kind == "Torus"]) + 1
            name = self.custom_name or f"Torus_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Torus",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                brep=brep,
                parameters={"radius_major": self.radius_major, "radius_minor": self.radius_minor}
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


# ==========================================
# 2D DRAFTING ENTITIES (AutoCAD ENTITIES)
# ==========================================

# Re-exported from Clean Architecture module: commands.line.line_command
# CreateLineCommand = CreateLineCommand

class CreatePolylineCommand(CADCommand):
    """AutoCAD PLINE / POLYLINE Command: Generates a 2D/3D Polyline entity."""

    def __init__(self, doc: CADDocument, points: list[tuple[float, float, float] | np.ndarray],
                 closed: bool = False, name: str = ""):
        super().__init__(doc, "Create Polyline")
        self.points = [np.array(p, dtype=np.float32) for p in points]
        self.closed = bool(closed)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_polyline_mesh(self.points, closed=self.closed)
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "polyline"]) + 1
            name = self.custom_name or f"Polyline_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            # Calculate total length
            total_len = 0.0
            for i in range(len(self.points) - 1):
                total_len += float(np.linalg.norm(self.points[i + 1] - self.points[i]))
            if self.closed and len(self.points) > 2:
                total_len += float(np.linalg.norm(self.points[0] - self.points[-1]))

            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Polyline",
                mesh=mesh,
                position=np.zeros(3, dtype=np.float32),
                color=layer_col,
                layer=layer,
                parameters={
                    "vertex_count": len(self.points),
                    "length": total_len,
                    "closed": self.closed,
                    "points": [tuple(float(c) for c in pt) for pt in self.points]
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


# Re-exported from Clean Architecture module: commands.circle.circle_command
# CreateCircleCommand = CreateCircleCommand

# Re-exported from Clean Architecture module: commands.arc.arc_command
# CreateArcCommand = CreateArcCommand

class CreateRectangleCommand(CADCommand):
    """AutoCAD RECTANG Command: Generates a 2D Rectangle entity from corner dimensions."""

    def __init__(self, doc: CADDocument, dx: float = 50.0, dy: float = 30.0,
                 position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 normal: tuple[float, float, float] = (0.0, 0.0, 1.0),
                 name: str = ""):
        super().__init__(doc, f"Create Rectangle ({dx:g}x{dy:g})")
        self.dx = float(dx)
        self.dy = float(dy)
        self.position = np.array(position, dtype=np.float32)
        self.normal = np.array(normal, dtype=np.float32)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_rectangle_mesh(self.dx, self.dy, normal=tuple(self.normal))
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "rectangle"]) + 1
            name = self.custom_name or f"Rectangle_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            area = abs(self.dx * self.dy)
            perimeter = 2.0 * (abs(self.dx) + abs(self.dy))
            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Rectangle",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "dx": self.dx, "dy": self.dy,
                    "area": area, "perimeter": perimeter,
                    "normal": tuple(float(x) for x in self.normal)
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreatePolygonCommand(CADCommand):
    """AutoCAD POLYGON Command: Generates a regular N-sided polygon."""

    def __init__(self, doc: CADDocument, sides: int = 6, radius: float = 25.0,
                 center: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 normal: tuple[float, float, float] = (0.0, 0.0, 1.0),
                 name: str = "", position: tuple[float, float, float] | None = None):
        super().__init__(doc, f"Create Polygon (Sides={sides}, R={radius:g})")
        self.sides = int(sides)
        self.radius = float(radius)
        if position is not None:
            center = position
        self.center = np.array(center, dtype=np.float32)
        self.normal = np.array(normal, dtype=np.float32)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_polygon_mesh(self.sides, self.radius, normal=tuple(self.normal))
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "polygon"]) + 1
            name = self.custom_name or f"Polygon_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            area = 0.5 * self.sides * (self.radius ** 2) * math.sin(2.0 * math.pi / self.sides)
            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Polygon",
                mesh=mesh,
                position=self.center.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "sides": self.sides, "radius": self.radius,
                    "area": area,
                    "normal": tuple(float(x) for x in self.normal)
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreateEllipseCommand(CADCommand):
    """AutoCAD ELLIPSE Command: Generates a 2D Ellipse entity."""

    def __init__(self, doc: CADDocument, radius_major: float = 30.0, radius_minor: float = 15.0,
                 center: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 normal: tuple[float, float, float] = (0.0, 0.0, 1.0),
                 name: str = "", position: tuple[float, float, float] | None = None):
        super().__init__(doc, f"Create Ellipse (A={radius_major:g}, B={radius_minor:g})")
        self.radius_major = float(radius_major)
        self.radius_minor = float(radius_minor)
        if position is not None:
            center = position
        self.center = np.array(center, dtype=np.float32)
        self.normal = np.array(normal, dtype=np.float32)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_ellipse_mesh(self.radius_major, self.radius_minor, normal=tuple(self.normal))
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "ellipse"]) + 1
            name = self.custom_name or f"Ellipse_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            area = float(math.pi * self.radius_major * self.radius_minor)
            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Ellipse",
                mesh=mesh,
                position=self.center.copy(),
                color=layer_col,
                layer=layer,
                parameters={
                    "radius_major": self.radius_major,
                    "radius_minor": self.radius_minor,
                    "area": area,
                    "normal": tuple(float(x) for x in self.normal)
                }
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class CreatePointCommand(CADCommand):
    """AutoCAD POINT Command: Generates a Point entity at (X, Y, Z)."""

    def __init__(self, doc: CADDocument, position: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 name: str = ""):
        super().__init__(doc, f"Create Point ({position[0]:g}, {position[1]:g}, {position[2]:g})")
        self.position = np.array(position, dtype=np.float32)
        self.custom_name = name
        self.created_obj: CADObject | None = None

    def execute(self) -> bool:
        if self.created_obj is None:
            mesh = create_point_mesh()
            count = len([o for o in self.doc.get_all_objects() if o.kind.lower() == "point"]) + 1
            name = self.custom_name or f"Point_{count}"
            layer = getattr(self.doc, "current_layer", "0")
            layer_col = self.doc.layers[layer].color if layer in self.doc.layers else (1.0, 1.0, 1.0, 1.0)
            self.created_obj = CADObject(
                obj_id=0,
                name=name,
                kind="Point",
                mesh=mesh,
                position=self.position.copy(),
                color=layer_col,
                layer=layer,
                parameters={"x": float(self.position[0]), "y": float(self.position[1]), "z": float(self.position[2])}
            )
        self.doc.add_object(self.created_obj)
        return True

    def undo(self):
        if self.created_obj:
            self.doc.remove_object(self.created_obj.obj_id)


class DeleteObjectCommand(CADCommand):
    """Command to delete a selected object."""

    def __init__(self, doc: CADDocument, obj_id: int):
        target = doc.get_object(obj_id)
        name = target.name if target else f"ID {obj_id}"
        super().__init__(doc, f"Delete {name}")
        self.obj_id = obj_id
        self.removed_obj: CADObject | None = None

    def execute(self) -> bool:
        self.removed_obj = self.doc.remove_object(self.obj_id)
        return self.removed_obj is not None

    def undo(self):
        if self.removed_obj:
            self.doc.add_object(self.removed_obj)
            self.doc.select_object(self.removed_obj.obj_id)
