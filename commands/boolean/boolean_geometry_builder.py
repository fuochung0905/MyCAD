# -*- coding: utf-8 -*-
"""
Boolean Geometry Builder
Clean Architecture: Domain geometry logic for CSG/Boolean modeling (UNION, SUBTRACT, INTERSECT)
leveraging OpenCASCADE (OCCT) and Mesh fallback.
"""
from __future__ import annotations
from typing import List, Tuple, Optional, Any
import numpy as np

from core.geometry import MeshData
from core.kernel_bridge import KernelBridge, occt_to_meshdata
from core.document import CADObject

try:
    from core.occt_api import OcctEngine
except (ImportError, ValueError):
    from ..core.occt_api import OcctEngine


class BooleanGeometryBuilder:
    """Computes Union, Subtraction, and Intersection between CADObject geometries."""

    @staticmethod
    def _to_world_geometry(obj: CADObject) -> Tuple[MeshData, Any]:
        """Returns mesh and OCCT brep shifted into World Coordinate System (WCS)."""
        kb = KernelBridge.get_instance()
        brep_w = None
        if obj.brep is not None and kb.has_occt:
            brep_w = OcctEngine.translate(obj.brep, float(obj.position[0]), float(obj.position[1]), float(obj.position[2]))

        mesh_w = obj.mesh.clone()
        if len(mesh_w.vertices) > 0 and np.any(obj.position != 0):
            mesh_w.vertices += obj.position
            if len(mesh_w.edges) > 0:
                mesh_w.edges += obj.position
        return mesh_w, brep_w

    @classmethod
    def build_union(cls, objs: List[CADObject]) -> Tuple[MeshData, Any]:
        """Calculates solid UNION across multiple objects."""
        if not objs:
            return MeshData(), None
        kb = KernelBridge.get_instance()
        curr_mesh, curr_brep = cls._to_world_geometry(objs[0])

        for tool in objs[1:]:
            tool_mesh, tool_brep = cls._to_world_geometry(tool)
            if curr_brep is not None and tool_brep is not None and kb.has_occt:
                try:
                    res_shape = OcctEngine.fuse(curr_brep, tool_brep)
                    new_mesh = occt_to_meshdata(res_shape)
                    if new_mesh is not None and len(new_mesh.vertices) > 0:
                        curr_mesh = new_mesh
                        curr_brep = res_shape
                        continue
                except Exception as e:
                    print(f"[BooleanGeometryBuilder] OCCT union error: {e}")

            # Mesh fallback
            try:
                curr_mesh = kb.boolean_union(curr_mesh, tool_mesh)
            except Exception:
                pass

        return curr_mesh, curr_brep

    @classmethod
    def build_subtract(cls, base_obj: CADObject, tool_objs: List[CADObject]) -> Tuple[MeshData, Any]:
        """Calculates solid SUBTRACT (base - tools)."""
        kb = KernelBridge.get_instance()
        curr_mesh, curr_brep = cls._to_world_geometry(base_obj)

        for tool in tool_objs:
            tool_mesh, tool_brep = cls._to_world_geometry(tool)
            if curr_brep is not None and tool_brep is not None and kb.has_occt:
                try:
                    res_shape = OcctEngine.cut(curr_brep, tool_brep)
                    new_mesh = occt_to_meshdata(res_shape)
                    if new_mesh is not None and len(new_mesh.vertices) > 0:
                        curr_mesh = new_mesh
                        curr_brep = res_shape
                        continue
                except Exception as e:
                    print(f"[BooleanGeometryBuilder] OCCT subtract error: {e}")

            # Mesh fallback
            try:
                curr_mesh = kb.boolean_difference(curr_mesh, tool_mesh)
            except Exception:
                pass

        return curr_mesh, curr_brep

    @classmethod
    def build_intersect(cls, objs: List[CADObject]) -> Tuple[MeshData, Any]:
        """Calculates solid INTERSECTION across multiple objects."""
        if not objs:
            return MeshData(), None
        kb = KernelBridge.get_instance()
        curr_mesh, curr_brep = cls._to_world_geometry(objs[0])

        for tool in objs[1:]:
            tool_mesh, tool_brep = cls._to_world_geometry(tool)
            if curr_brep is not None and tool_brep is not None and kb.has_occt:
                try:
                    res_shape = OcctEngine.common(curr_brep, tool_brep)
                    new_mesh = occt_to_meshdata(res_shape)
                    if new_mesh is not None and len(new_mesh.vertices) > 0:
                        curr_mesh = new_mesh
                        curr_brep = res_shape
                        continue
                except Exception as e:
                    print(f"[BooleanGeometryBuilder] OCCT intersect error: {e}")

            # Mesh fallback
            try:
                curr_mesh = kb.boolean_intersection(curr_mesh, tool_mesh)
            except Exception:
                pass

        return curr_mesh, curr_brep
