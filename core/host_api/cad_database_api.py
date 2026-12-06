# -*- coding: utf-8 -*-
"""
AutoCAD-compatible Database, Transaction, Layer, Block, Metadata (XData/ExtDict/NOD),
EntityWriter, EntityInfo, and DXF Export APIs for MyCAD.
"""

from __future__ import annotations
import copy
import math
import os
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple
import numpy as np

from core.domain.document import CADDocument, CADLayer, CADObject
from core.domain.geometry import (
    MeshData,
    create_line_mesh,
    create_circle_mesh,
    create_arc_mesh,
    create_polyline_mesh,
    create_box_mesh,
)
from .aci_colors import aci_to_rgba, rgba_to_aci
from .solid_api import SolidApiService, shape_to_mesh_data, _matrix4_to_trsf

from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy, BRepBuilderAPI_Transform


def _identity_matrix4() -> List[float]:
    return [
        1.0, 0.0, 0.0, 0.0,
        0.0, 1.0, 0.0, 0.0,
        0.0, 0.0, 1.0, 0.0,
        0.0, 0.0, 0.0, 1.0,
    ]


def _apply_matrix4(m: List[float], p: Tuple[float, float, float]) -> Tuple[float, float, float]:
    x, y, z = float(p[0]), float(p[1]), float(p[2])
    return (
        m[0] * x + m[1] * y + m[2] * z + m[3],
        m[4] * x + m[5] * y + m[6] * z + m[7],
        m[8] * x + m[9] * y + m[10] * z + m[11],
    )


def _mul_matrix4(a: List[float], b: List[float]) -> List[float]:
    res = [0.0] * 16
    for r in range(4):
        for c in range(4):
            res[r * 4 + c] = sum(a[r * 4 + k] * b[k * 4 + c] for k in range(4))
    return res


def _ocs_to_wcs_matrix(normal: Tuple[float, float, float], elevation: float = 0.0) -> List[float]:
    """AutoCAD Arbitrary Axis Algorithm: computes OCS -> WCS 4x4 matrix."""
    nx, ny, nz = float(normal[0]), float(normal[1]), float(normal[2])
    length = math.sqrt(nx * nx + ny * ny + nz * nz)
    if length < 1e-12:
        nx, ny, nz = 0.0, 0.0, 1.0
    else:
        nx, ny, nz = nx / length, ny / length, nz / length
    az = np.array([nx, ny, nz], dtype=float)
    if abs(nx) < 1.0 / 64.0 and abs(ny) < 1.0 / 64.0:
        ax = np.cross(np.array([0.0, 1.0, 0.0]), az)
    else:
        ax = np.cross(np.array([0.0, 0.0, 1.0]), az)
    ax = ax / np.linalg.norm(ax)
    ay = np.cross(az, ax)
    tx, ty, tz = az * float(elevation)
    return [
        float(ax[0]), float(ay[0]), float(az[0]), float(tx),
        float(ax[1]), float(ay[1]), float(az[1]), float(ty),
        float(ax[2]), float(ay[2]), float(az[2]), float(tz),
        0.0, 0.0, 0.0, 1.0,
    ]


@dataclass
class BlockDefinition:
    name: str
    description: str = ""
    entity_ids: List[int] = field(default_factory=list)
    entities: List[CADObject] = field(default_factory=list)


class CadDatabaseApi:
    """
    Wraps a MyCAD CADDocument with full AutoCAD-compatible Database APIs:
    - Persistent integer/hex handles
    - Transactions (Commit / Rollback)
    - Layers (ACI color, linetype, lineweight, plottable)
    - BlockTable (DefineBlock, HasBlock, BlockContents, GroupIntoBlock, Insert)
    - Extension Dictionary (EntityData), XData (EntityTag), Named Objects Dictionary (DocumentData)
    - EntityWriter & EntityInfo & DeepClone & Explode & DXF Export
    """

    def __init__(self, doc: Optional[CADDocument] = None, solids: Optional[SolidApiService] = None) -> None:
        self.doc: CADDocument = doc if doc is not None else CADDocument()
        self.solids: SolidApiService = solids if solids is not None else SolidApiService()
        self._next_handle: int = 1000
        self._handle_to_id: Dict[int, int] = {}
        self._blocks: Dict[str, BlockDefinition] = {}
        self._document_data: Dict[str, str] = {}
        self._entity_data: Dict[int, Dict[str, str]] = {}
        self._entity_tags: Dict[int, Dict[str, str]] = {}
        self._layer_meta: Dict[str, Dict[str, Any]] = {}
        self._erased_ids: set[int] = set()
        self._active_tx: Optional[CadTransaction] = None

        # Ensure existing objects have handles
        for obj in self.doc.get_all_objects():
            self._ensure_handle(obj)

    @property
    def file_path(self) -> str:
        return getattr(self.doc, "current_drawing_path", "") or ""

    def _ensure_handle(self, obj: CADObject) -> int:
        if obj.handle:
            try:
                h = int(obj.handle, 16)
                self._handle_to_id[h] = obj.obj_id
                if h >= self._next_handle:
                    self._next_handle = h + 1
                return h
            except ValueError:
                pass
        h = self._next_handle
        self._next_handle += 1
        obj.handle = format(h, "X")
        self._handle_to_id[h] = obj.obj_id
        return h

    def get_handle(self, obj_id: int) -> int:
        obj = self.doc.get_object(obj_id)
        if obj is None:
            return 0
        return self._ensure_handle(obj)

    def find_by_handle(self, handle: int) -> int:
        oid = self._handle_to_id.get(int(handle))
        if oid is not None and self.doc.get_object(oid) is not None and oid not in self._erased_ids:
            return oid
        return 0

    def start_transaction(self, read_only: bool = False) -> "CadTransaction":
        tx = CadTransaction(self, read_only=read_only)
        return tx

    # ---- Snapshot / Rollback support ----

    def _create_snapshot(self) -> Dict[str, Any]:
        return {
            "objects": {oid: obj.clone() for oid, obj in self.doc._objects.items()},
            "next_id": self.doc._next_id,
            "selected_ids": set(self.doc._selected_ids),
            "layers": copy.deepcopy(self.doc.layers),
            "handle_to_id": dict(self._handle_to_id),
            "next_handle": self._next_handle,
            "blocks": copy.deepcopy(self._blocks),
            "document_data": dict(self._document_data),
            "entity_data": copy.deepcopy(self._entity_data),
            "entity_tags": copy.deepcopy(self._entity_tags),
            "layer_meta": copy.deepcopy(self._layer_meta),
            "erased_ids": set(self._erased_ids),
        }

    def _restore_snapshot(self, snap: Dict[str, Any]) -> None:
        self.doc._objects = snap["objects"]
        self.doc._next_id = snap["next_id"]
        self.doc._selected_ids = snap["selected_ids"]
        self.doc.layers = snap["layers"]
        self._handle_to_id = snap["handle_to_id"]
        self._next_handle = snap["next_handle"]
        self._blocks = snap["blocks"]
        self._document_data = snap["document_data"]
        self._entity_data = snap["entity_data"]
        self._entity_tags = snap["entity_tags"]
        self._layer_meta = snap["layer_meta"]
        self._erased_ids = snap["erased_ids"]
        self.doc.notify_doc_changed()

    # ---- Style & Layer helpers ----

    def _apply_style(self, obj: CADObject, style: Optional[Dict[str, Any]]) -> None:
        if not style:
            return
        if style.get("Layer"):
            layer_name = str(style["Layer"])
            if layer_name not in self.doc.layers:
                self.ensure_layer(layer_name, 7)
            obj.layer = layer_name
        if style.get("ColorIndex") is not None:
            aci = int(style["ColorIndex"])
            obj.parameters["color_index"] = aci
            if aci == 256:  # ByLayer
                lyr = self.doc.get_layer(obj.layer)
                if lyr:
                    obj.color = lyr.color
            else:
                obj.color = aci_to_rgba(aci)
        if style.get("Linetype"):
            obj.linetype = str(style["Linetype"])
        if style.get("LineWeight") is not None:
            obj.lineweight = float(style["LineWeight"]) / 100.0 if int(style["LineWeight"]) >= 0 else 0.0
            obj.parameters["lineweight_100"] = int(style["LineWeight"])
        if style.get("TransparencyPercent") is not None:
            obj.parameters["transparency"] = int(style["TransparencyPercent"])

    def ensure_layer(
        self,
        name: str,
        color_index: int = 7,
        linetype: Optional[str] = None,
        lineweight: Optional[int] = None,
        plottable: bool = True,
        description: str = "",
    ) -> None:
        rgba = aci_to_rgba(color_index)
        lt = linetype or "Continuous"
        lw = float(lineweight) / 100.0 if (lineweight is not None and lineweight >= 0) else 0.0
        existing = self.doc.get_layer(name)
        if existing is None:
            self.doc.add_layer(CADLayer(name=name, color=rgba, linetype=lt, lineweight=lw))
        else:
            existing.color = rgba
            if linetype:
                existing.linetype = lt
            if lineweight is not None:
                existing.lineweight = lw
        self._layer_meta[name] = {
            "ColorIndex": int(color_index),
            "Linetype": lt,
            "LineWeight": lineweight,
            "Plottable": bool(plottable),
            "Description": description,
        }

    def get_layers(self) -> List[Dict[str, Any]]:
        result = []
        for name, lyr in self.doc.layers.items():
            meta = self._layer_meta.get(name, {})
            result.append({
                "Name": name,
                "ColorIndex": meta.get("ColorIndex", rgba_to_aci(lyr.color)),
                "Linetype": lyr.linetype,
                "LineWeight": meta.get("LineWeight"),
                "Plottable": meta.get("Plottable", True),
                "Description": meta.get("Description", ""),
            })
        return result

    # ---- Entity creation ----

    def _register_object(self, obj: CADObject, style: Optional[Dict[str, Any]] = None, target_list: Optional[List[CADObject]] = None) -> int:
        if target_list is not None:
            # Block definition mode: assign temp id & handle
            obj.obj_id = self.doc._next_id
            self.doc._next_id += 1
            self._apply_style(obj, style)
            self._ensure_handle(obj)
            target_list.append(obj)
            return obj.obj_id
        self._apply_style(obj, style)
        oid = self.doc.add_object(obj)
        self._ensure_handle(obj)
        return oid

    def add_line(self, start: List[float], end: List[float], style: Optional[Dict[str, Any]] = None, target_list: Optional[List[CADObject]] = None) -> int:
        p1 = np.array(start, dtype=np.float32)
        p2 = np.array(end, dtype=np.float32)
        mesh = create_line_mesh(p1, p2)
        obj = CADObject(
            obj_id=0,
            name="Line",
            kind="LINE",
            mesh=mesh,
            parameters={"start": [float(x) for x in start], "end": [float(x) for x in end]},
        )
        return self._register_object(obj, style, target_list)

    def add_circle(self, center: List[float], radius: float, normal: Optional[List[float]] = None, style: Optional[Dict[str, Any]] = None, target_list: Optional[List[CADObject]] = None) -> int:
        nrm = tuple(float(x) for x in (normal or [0.0, 0.0, 1.0]))
        mesh = create_circle_mesh(float(radius), normal=nrm)
        c_arr = np.array(center, dtype=np.float32)
        if len(mesh.vertices) > 0:
            mesh.vertices = mesh.vertices + c_arr
        if len(mesh.edges) > 0:
            mesh.edges = mesh.edges + c_arr
        mesh._cached_bb = None
        obj = CADObject(
            obj_id=0,
            name="Circle",
            kind="CIRCLE",
            mesh=mesh,
            parameters={"center": [float(x) for x in center], "radius": float(radius), "normal": list(nrm)},
        )
        return self._register_object(obj, style, target_list)

    def add_arc(self, center: List[float], radius: float, start_angle: float, end_angle: float, normal: Optional[List[float]] = None, style: Optional[Dict[str, Any]] = None, target_list: Optional[List[CADObject]] = None) -> int:
        nrm = tuple(float(x) for x in (normal or [0.0, 0.0, 1.0]))
        mesh = create_arc_mesh(
            float(radius),
            math.degrees(float(start_angle)),
            math.degrees(float(end_angle)),
            normal=nrm,
        )
        c_arr = np.array(center, dtype=np.float32)
        if len(mesh.vertices) > 0:
            mesh.vertices = mesh.vertices + c_arr
        if len(mesh.edges) > 0:
            mesh.edges = mesh.edges + c_arr
        mesh._cached_bb = None
        obj = CADObject(
            obj_id=0,
            name="Arc",
            kind="ARC",
            mesh=mesh,
            parameters={
                "center": [float(x) for x in center],
                "radius": float(radius),
                "start_angle": float(start_angle),
                "end_angle": float(end_angle),
                "normal": list(nrm),
            },
        )
        return self._register_object(obj, style, target_list)

    def add_polyline(self, vertices: List[Dict[str, Any]], closed: bool, elevation: float = 0.0, normal: Optional[List[float]] = None, style: Optional[Dict[str, Any]] = None, target_list: Optional[List[CADObject]] = None) -> int:
        nrm = tuple(normal or [0.0, 0.0, 1.0])
        ocs_mat = _ocs_to_wcs_matrix(nrm, elevation)
        pts_3d: List[Tuple[float, float, float]] = []
        norm_verts: List[Dict[str, float]] = []
        for v in vertices:
            vx, vy = float(v["X"]), float(v["Y"])
            bulge = float(v.get("Bulge", 0.0))
            norm_verts.append({"X": vx, "Y": vy, "Bulge": bulge})
            pts_3d.append(_apply_matrix4(ocs_mat, (vx, vy, 0.0)))

        mesh = create_polyline_mesh([np.array(p, dtype=np.float32) for p in pts_3d], closed=bool(closed))
        obj = CADObject(
            obj_id=0,
            name="Polyline",
            kind="LWPOLYLINE",
            mesh=mesh,
            parameters={
                "vertices": norm_verts,
                "closed": bool(closed),
                "elevation": float(elevation),
                "normal": list(nrm),
                "points": [list(p) for p in pts_3d],
            },
        )
        return self._register_object(obj, style, target_list)

    def add_polyline3d(self, points: List[List[float]], closed: bool, style: Optional[Dict[str, Any]] = None, target_list: Optional[List[CADObject]] = None) -> int:
        pts = [np.array(p, dtype=np.float32) for p in points]
        mesh = create_polyline_mesh(pts, closed=bool(closed))
        obj = CADObject(
            obj_id=0,
            name="Polyline3D",
            kind="3DPOLY",
            mesh=mesh,
            parameters={"points": [[float(c) for c in p] for p in points], "closed": bool(closed)},
        )
        return self._register_object(obj, style, target_list)

    def add_text(self, position: List[float], text: str, height: float, rotation: float = 0.0, justify: str = "Left", style: Optional[Dict[str, Any]] = None, target_list: Optional[List[CADObject]] = None) -> int:
        p = np.array(position, dtype=np.float32)
        w = max(len(text) * float(height) * 0.6, 0.1)
        mesh = create_line_mesh(p, p + np.array([w, 0.0, 0.0], dtype=np.float32))
        obj = CADObject(
            obj_id=0,
            name="Text",
            kind="TEXT",
            mesh=mesh,
            parameters={"position": [float(x) for x in position], "text": str(text), "height": float(height), "rotation": float(rotation), "justify": str(justify)},
        )
        return self._register_object(obj, style, target_list)

    def add_mtext(self, location: List[float], contents: str, height: float, width: float = 0.0, normal: Optional[List[float]] = None, style: Optional[Dict[str, Any]] = None, target_list: Optional[List[CADObject]] = None) -> int:
        p = np.array(location, dtype=np.float32)
        w = float(width) if width > 0 else max(len(contents) * float(height) * 0.6, 0.1)
        mesh = create_line_mesh(p, p + np.array([w, 0.0, 0.0], dtype=np.float32))
        obj = CADObject(
            obj_id=0,
            name="MText",
            kind="MTEXT",
            mesh=mesh,
            parameters={"position": [float(x) for x in location], "text": str(contents), "height": float(height), "width": float(width), "normal": list(normal or [0, 0, 1])},
        )
        return self._register_object(obj, style, target_list)

    def add_solid(self, solid_id: str, style: Optional[Dict[str, Any]] = None, target_list: Optional[List[CADObject]] = None) -> int:
        rec = self.solids.get_record(solid_id)
        mesh = shape_to_mesh_data(rec.shape) if rec.shape is not None else MeshData(
            vertices=np.zeros((0, 3), dtype=np.float32),
            normals=np.zeros((0, 3), dtype=np.float32),
            triangles=np.zeros((0, 3), dtype=np.uint32),
            edges=np.zeros((0, 2, 3), dtype=np.float32),
        )
        obj = CADObject(
            obj_id=0,
            name="Solid3d",
            kind="3DSOLID",
            mesh=mesh,
            brep=rec.shape,
        )
        oid = self._register_object(obj, style, target_list)
        # Ownership transferred to drawing; remove in-memory handle
        self.solids.dispose_solid(solid_id)
        return oid

    def add_block_reference(self, block_name: str, transform: List[float], style: Optional[Dict[str, Any]] = None, target_list: Optional[List[CADObject]] = None) -> int:
        if block_name not in self._blocks:
            raise KeyError(f"Block '{block_name}' is not defined.")
        blk = self._blocks[block_name]
        # Build combined preview mesh from block entities
        all_edges = []
        for ent in blk.entities:
            if len(ent.mesh.edges) > 0:
                for seg in ent.mesh.edges:
                    p1 = _apply_matrix4(transform, tuple(seg[0]))
                    p2 = _apply_matrix4(transform, tuple(seg[1]))
                    all_edges.append([p1, p2])
        edges_np = np.array(all_edges, dtype=np.float32) if all_edges else np.zeros((0, 2, 3), dtype=np.float32)
        verts_np = edges_np.reshape(-1, 3) if len(edges_np) > 0 else np.zeros((1, 3), dtype=np.float32)
        mesh = MeshData(vertices=verts_np, normals=np.zeros_like(verts_np), triangles=np.zeros((0, 3), dtype=np.uint32), edges=edges_np)
        obj = CADObject(
            obj_id=0,
            name=f"Insert_{block_name}",
            kind="INSERT",
            mesh=mesh,
            parameters={"block_name": block_name, "block_transform": list(transform)},
        )
        return self._register_object(obj, style, target_list)

    def add_dimension(self, dim_kind: str, params: Dict[str, Any], style: Optional[Dict[str, Any]] = None, target_list: Optional[List[CADObject]] = None) -> int:
        p1 = np.array(params.get("p1", [0, 0, 0]), dtype=np.float32)
        p2 = np.array(params.get("p2", [1, 0, 0]), dtype=np.float32)
        mesh = create_line_mesh(p1, p2)
        obj = CADObject(
            obj_id=0,
            name=f"Dim_{dim_kind}",
            kind="DIMENSION",
            mesh=mesh,
            parameters={"dim_kind": dim_kind, **params},
        )
        return self._register_object(obj, style, target_list)

    def add_table(self, table_def: Dict[str, Any], style: Optional[Dict[str, Any]] = None, target_list: Optional[List[CADObject]] = None) -> int:
        pos = np.array(table_def.get("Position", [0, 0, 0]), dtype=np.float32)
        cols = max(len(table_def.get("Headers", [])), 1)
        rows = len(table_def.get("Rows", [])) + (1 if table_def.get("Title") else 0) + (1 if table_def.get("Headers") else 0)
        w = cols * float(table_def.get("ColumnWidth", 40.0))
        h = max(rows, 1) * float(table_def.get("RowHeight", 8.0))
        mesh = create_polyline_mesh([
            pos,
            pos + np.array([w, 0, 0], dtype=np.float32),
            pos + np.array([w, -h, 0], dtype=np.float32),
            pos + np.array([0, -h, 0], dtype=np.float32),
        ], closed=True)
        obj = CADObject(
            obj_id=0,
            name="Table",
            kind="TABLE",
            mesh=mesh,
            parameters={"table": table_def, "title": table_def.get("Title", "")},
        )
        return self._register_object(obj, style, target_list)

    # ---- Query & Modify ----

    def exists(self, obj_id: int) -> bool:
        return obj_id not in self._erased_ids and self.doc.get_object(obj_id) is not None

    def model_space_entities(self) -> List[int]:
        return [obj.obj_id for obj in self.doc.get_all_objects() if obj.obj_id not in self._erased_ids]

    def get_bounds(self, obj_id: int) -> Optional[Dict[str, List[float]]]:
        obj = self.doc.get_object(obj_id)
        if obj is None or obj_id in self._erased_ids:
            return None
        bmin, bmax = obj.get_world_bounds()
        return {"Min": [float(bmin[0]), float(bmin[1]), float(bmin[2])], "Max": [float(bmax[0]), float(bmax[1]), float(bmax[2])]}

    def get_info(self, obj_id: int) -> Dict[str, Any]:
        obj = self.doc.get_object(obj_id)
        is_erased = obj is None or obj_id in self._erased_ids
        if obj is None:
            return {"Id": obj_id, "Handle": 0, "Kind": "Unknown", "IsErased": True}

        handle = self._ensure_handle(obj)
        kind_map = {
            "LINE": "Line",
            "CIRCLE": "Circle",
            "ARC": "Arc",
            "LWPOLYLINE": "Polyline",
            "POLYLINE": "Polyline",
            "3DPOLY": "Polyline3d",
            "TEXT": "Text",
            "MTEXT": "MText",
            "INSERT": "BlockReference",
            "3DSOLID": "Solid3d",
            "DIMENSION": "Dimension",
            "TABLE": "Table",
        }
        kind = kind_map.get(obj.kind.upper(), "Other")
        p = obj.parameters
        bounds = self.get_bounds(obj_id)

        info: Dict[str, Any] = {
            "Id": obj_id,
            "Handle": handle,
            "Kind": kind,
            "NativeTypeName": f"MyCAD.{obj.kind}",
            "Layer": obj.layer,
            "ColorIndex": int(p.get("color_index", 256)),
            "Linetype": obj.linetype,
            "Bounds": bounds,
            "IsErased": is_erased,
            "IsCurve": kind in ("Line", "Circle", "Arc", "Polyline", "Polyline3d"),
            "IsClosed": bool(p.get("closed", kind == "Circle")),
            "StartPoint": [0.0, 0.0, 0.0],
            "EndPoint": [0.0, 0.0, 0.0],
            "Length": 0.0,
            "Center": [0.0, 0.0, 0.0],
            "Radius": 0.0,
            "Normal": [0.0, 0.0, 1.0],
            "StartAngle": 0.0,
            "EndAngle": 0.0,
            "Vertices": [],
            "Elevation": float(p.get("elevation", 0.0)),
            "Points": [],
            "Text": str(p.get("text", "")),
            "TextHeight": float(p.get("height", 0.0)),
            "Position": [float(x) for x in p.get("position", obj.position.tolist())],
            "BlockName": str(p.get("block_name", "")),
            "BlockTransform": p.get("block_transform", _identity_matrix4()),
            "TableTitle": str(p.get("title", "")),
        }

        if kind == "Line":
            s = p.get("start", [0, 0, 0])
            e = p.get("end", [0, 0, 0])
            info["StartPoint"] = [float(x) for x in s]
            info["EndPoint"] = [float(x) for x in e]
            info["Length"] = float(math.dist(s, e))
        elif kind == "Circle":
            c = p.get("center", [0, 0, 0])
            r = float(p.get("radius", 0.0))
            info["Center"] = [float(x) for x in c]
            info["Radius"] = r
            info["Normal"] = p.get("normal", [0, 0, 1])
            info["Length"] = 2.0 * math.pi * r
        elif kind == "Arc":
            c = p.get("center", [0, 0, 0])
            r = float(p.get("radius", 0.0))
            sa = float(p.get("start_angle", 0.0))
            ea = float(p.get("end_angle", 0.0))
            sweep = (ea - sa) % (2.0 * math.pi)
            info["Center"] = [float(x) for x in c]
            info["Radius"] = r
            info["StartAngle"] = sa
            info["EndAngle"] = ea
            info["Normal"] = p.get("normal", [0, 0, 1])
            info["Length"] = r * sweep
        elif kind == "Polyline":
            verts = p.get("vertices", [])
            pts = p.get("points", [])
            info["Vertices"] = verts
            info["Points"] = pts
            info["Normal"] = p.get("normal", [0, 0, 1])
            if pts:
                info["StartPoint"] = pts[0]
                info["EndPoint"] = pts[0] if info["IsClosed"] else pts[-1]
                total = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
                if info["IsClosed"] and len(pts) > 1:
                    total += math.dist(pts[-1], pts[0])
                info["Length"] = float(total)
        elif kind == "Polyline3d":
            pts = p.get("points", [])
            info["Points"] = pts
            if pts:
                info["StartPoint"] = pts[0]
                info["EndPoint"] = pts[0] if info["IsClosed"] else pts[-1]
                total = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
                if info["IsClosed"] and len(pts) > 1:
                    total += math.dist(pts[-1], pts[0])
                info["Length"] = float(total)

        return info

    def transform_entity(self, obj_id: int, matrix4: List[float]) -> None:
        obj = self.doc.get_object(obj_id)
        if obj is None or obj_id in self._erased_ids:
            raise KeyError(f"Entity {obj_id} does not exist.")

        # Transform mesh vertices and edges
        if len(obj.mesh.vertices) > 0:
            new_verts = np.array([_apply_matrix4(matrix4, tuple(v)) for v in obj.mesh.vertices], dtype=np.float32)
            obj.mesh.vertices = new_verts
        if len(obj.mesh.edges) > 0:
            new_edges = np.array(
                [[_apply_matrix4(matrix4, tuple(e[0])), _apply_matrix4(matrix4, tuple(e[1]))] for e in obj.mesh.edges],
                dtype=np.float32,
            )
            obj.mesh.edges = new_edges
        obj.mesh._cached_bb = None

        # Transform B-Rep if present
        if obj.brep is not None:
            trsf = _matrix4_to_trsf(matrix4)
            obj.brep = BRepBuilderAPI_Transform(obj.brep, trsf, True).Shape()

        # Transform stored parameters
        p = obj.parameters
        if "start" in p and "end" in p:
            p["start"] = list(_apply_matrix4(matrix4, tuple(p["start"])))
            p["end"] = list(_apply_matrix4(matrix4, tuple(p["end"])))
        if "center" in p:
            p["center"] = list(_apply_matrix4(matrix4, tuple(p["center"])))
        if "position" in p:
            p["position"] = list(_apply_matrix4(matrix4, tuple(p["position"])))
        if "points" in p:
            p["points"] = [list(_apply_matrix4(matrix4, tuple(pt))) for pt in p["points"]]
        if "block_transform" in p:
            p["block_transform"] = _mul_matrix4(matrix4, p["block_transform"])

        self.doc.notify_doc_changed()

    def erase_entity(self, obj_id: int) -> None:
        if obj_id in self._erased_ids or self.doc.get_object(obj_id) is None:
            return
        self._erased_ids.add(obj_id)
        self.doc.remove_object(obj_id)

    def set_style(self, obj_id: int, style: Dict[str, Any]) -> None:
        obj = self.doc.get_object(obj_id)
        if obj is None or obj_id in self._erased_ids:
            raise KeyError(f"Entity {obj_id} does not exist.")
        self._apply_style(obj, style)
        self.doc.notify_doc_changed()

    def deep_clone(self, ids: List[int]) -> Dict[int, int]:
        mapping: Dict[int, int] = {}
        for oid in ids:
            obj = self.doc.get_object(oid)
            if obj is None or oid in self._erased_ids:
                continue
            cloned = obj.clone()
            cloned.obj_id = 0
            cloned.handle = ""
            new_id = self.doc.add_object(cloned)
            self._ensure_handle(cloned)
            if oid in self._entity_data:
                self._entity_data[new_id] = dict(self._entity_data[oid])
            if oid in self._entity_tags:
                self._entity_tags[new_id] = dict(self._entity_tags[oid])
            mapping[oid] = new_id
        return mapping

    # ---- Blocks ----

    def has_block(self, name: str) -> bool:
        return name in self._blocks

    def define_block(self, name: str, build_fn: Optional[Callable[[List[CADObject]], None]] = None, description: str = "") -> BlockDefinition:
        entities: List[CADObject] = []
        if build_fn is not None:
            build_fn(entities)
        blk = BlockDefinition(name=name, description=description, entity_ids=[e.obj_id for e in entities], entities=entities)
        self._blocks[name] = blk
        return blk

    def block_contents(self, name: str) -> List[int]:
        blk = self._blocks.get(name)
        if blk is None:
            return []
        return [e.obj_id for e in blk.entities]

    def group_into_block(self, ids: List[int], block_name: str, base_point: List[float]) -> int:
        bx, by, bz = float(base_point[0]), float(base_point[1]), float(base_point[2])
        inv_mat = [
            1.0, 0.0, 0.0, -bx,
            0.0, 1.0, 0.0, -by,
            0.0, 0.0, 1.0, -bz,
            0.0, 0.0, 0.0, 1.0,
        ]
        blk_entities: List[CADObject] = []
        for oid in ids:
            obj = self.doc.get_object(oid)
            if obj is None or oid in self._erased_ids:
                continue
            cloned = obj.clone()
            # Shift to block local coordinates
            if len(cloned.mesh.vertices) > 0:
                cloned.mesh.vertices = np.array([_apply_matrix4(inv_mat, tuple(v)) for v in cloned.mesh.vertices], dtype=np.float32)
            if len(cloned.mesh.edges) > 0:
                cloned.mesh.edges = np.array(
                    [[_apply_matrix4(inv_mat, tuple(e[0])), _apply_matrix4(inv_mat, tuple(e[1]))] for e in cloned.mesh.edges],
                    dtype=np.float32,
                )
            cloned.mesh._cached_bb = None
            blk_entities.append(cloned)
            self.erase_entity(oid)

        self._blocks[block_name] = BlockDefinition(
            name=block_name,
            entity_ids=[e.obj_id for e in blk_entities],
            entities=blk_entities,
        )
        fwd_mat = [
            1.0, 0.0, 0.0, bx,
            0.0, 1.0, 0.0, by,
            0.0, 0.0, 1.0, bz,
            0.0, 0.0, 0.0, 1.0,
        ]
        return self.add_block_reference(block_name, fwd_mat)

    def explode(self, obj_id: int) -> List[Dict[str, Any]]:
        obj = self.doc.get_object(obj_id)
        if obj is None or obj_id in self._erased_ids:
            return []
        result: List[Dict[str, Any]] = []
        if obj.kind == "INSERT":
            bname = obj.parameters.get("block_name", "")
            btrsf = obj.parameters.get("block_transform", _identity_matrix4())
            blk = self._blocks.get(bname)
            if blk:
                for sub in blk.entities:
                    sub_copy = sub.clone()
                    # Temporary transform for info extraction
                    if "start" in sub_copy.parameters and "end" in sub_copy.parameters:
                        s = _apply_matrix4(btrsf, tuple(sub_copy.parameters["start"]))
                        e = _apply_matrix4(btrsf, tuple(sub_copy.parameters["end"]))
                        result.append({"Kind": "Line", "StartPoint": list(s), "EndPoint": list(e), "Length": math.dist(s, e), "IsCurve": True})
                    else:
                        result.append({"Kind": sub_copy.kind, "Layer": sub_copy.layer})
        elif obj.kind == "LWPOLYLINE":
            pts = obj.parameters.get("points", [])
            closed = obj.parameters.get("closed", False)
            count = len(pts) if closed else max(len(pts) - 1, 0)
            for i in range(count):
                p1 = pts[i]
                p2 = pts[(i + 1) % len(pts)]
                result.append({"Kind": "Line", "StartPoint": p1, "EndPoint": p2, "Length": math.dist(p1, p2), "IsCurve": True})
        return result

    # ---- Metadata (Extension Dictionary, XData, Named Objects Dictionary) ----

    def read_entity_data(self, obj_id: int, key: str) -> Optional[str]:
        return self._entity_data.get(obj_id, {}).get(key)

    def write_entity_data(self, obj_id: int, key: str, value: str) -> None:
        self._entity_data.setdefault(obj_id, {})[key] = str(value)

    def remove_entity_data(self, obj_id: int, key: str) -> None:
        if obj_id in self._entity_data:
            self._entity_data[obj_id].pop(key, None)

    def get_entity_data_keys(self, obj_id: int) -> List[str]:
        return list(self._entity_data.get(obj_id, {}).keys())

    def read_entity_tag(self, obj_id: int, app_name: str) -> Optional[str]:
        return self._entity_tags.get(obj_id, {}).get(app_name)

    def write_entity_tag(self, obj_id: int, app_name: str, value: str) -> None:
        self._entity_tags.setdefault(obj_id, {})[app_name] = str(value)

    def read_document_data(self, key: str) -> Optional[str]:
        return self._document_data.get(key)

    def write_document_data(self, key: str, value: str) -> None:
        self._document_data[key] = str(value)

    # ---- Solids in drawing ----

    def open_solid(self, obj_id: int) -> str:
        obj = self.doc.get_object(obj_id)
        if obj is None or obj_id in self._erased_ids or obj.brep is None:
            raise KeyError(f"Solid entity {obj_id} not found or has no B-Rep.")
        return self.solids._register(obj.brep, in_drawing=True, entity_id=obj_id)

    def collect_solid_copies(self, obj_id: int) -> List[str]:
        obj = self.doc.get_object(obj_id)
        if obj is None or obj_id in self._erased_ids:
            return []
        result: List[str] = []
        if obj.brep is not None:
            copied = BRepBuilderAPI_Copy(obj.brep).Shape()
            result.append(self.solids._register(copied))
        elif obj.kind == "INSERT":
            bname = obj.parameters.get("block_name", "")
            btrsf = obj.parameters.get("block_transform", _identity_matrix4())
            blk = self._blocks.get(bname)
            if blk:
                trsf = _matrix4_to_trsf(btrsf)
                for sub in blk.entities:
                    if sub.brep is not None:
                        transformed = BRepBuilderAPI_Transform(sub.brep, trsf, True).Shape()
                        result.append(self.solids._register(transformed))
        return result

    # ---- DXF Export ----

    def export_dxf(self, request: Dict[str, Any]) -> None:
        file_path = request["FilePath"]
        layer_of_entity: Dict[int, str] = {int(k): v for k, v in request.get("LayerOfEntity", {}).items()}
        target_layers: Dict[str, int] = request.get("TargetLayers", {})
        transform: List[float] = request.get("Transform", _identity_matrix4())

        os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
        lines: List[str] = [
            "0", "SECTION",
            "2", "HEADER",
            "9", "$ACADVER",
            "1", "AC1015",  # R2000
            "0", "ENDSEC",
            "0", "SECTION",
            "2", "TABLES",
            "0", "TABLE",
            "2", "LAYER",
        ]
        for lname, aci in target_layers.items():
            lines.extend(["0", "LAYER", "2", str(lname), "70", "0", "62", str(int(aci)), "6", "CONTINUOUS"])
        lines.extend(["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"])

        for eid, target_layer in layer_of_entity.items():
            obj = self.doc.get_object(eid)
            if obj is None or eid in self._erased_ids:
                continue
            p = obj.parameters
            if obj.kind == "LINE":
                s = _apply_matrix4(transform, tuple(p["start"]))
                e = _apply_matrix4(transform, tuple(p["end"]))
                lines.extend([
                    "0", "LINE", "8", target_layer,
                    "10", f"{s[0]:.6f}", "20", f"{s[1]:.6f}", "30", f"{s[2]:.6f}",
                    "11", f"{e[0]:.6f}", "21", f"{e[1]:.6f}", "31", f"{e[2]:.6f}",
                ])
            elif obj.kind == "CIRCLE":
                c = _apply_matrix4(transform, tuple(p["center"]))
                lines.extend([
                    "0", "CIRCLE", "8", target_layer,
                    "10", f"{c[0]:.6f}", "20", f"{c[1]:.6f}", "30", f"{c[2]:.6f}",
                    "40", f"{float(p['radius']):.6f}",
                ])
            elif obj.kind == "ARC":
                c = _apply_matrix4(transform, tuple(p["center"]))
                lines.extend([
                    "0", "ARC", "8", target_layer,
                    "10", f"{c[0]:.6f}", "20", f"{c[1]:.6f}", "30", f"{c[2]:.6f}",
                    "40", f"{float(p['radius']):.6f}",
                    "50", f"{math.degrees(float(p['start_angle'])):.6f}",
                    "51", f"{math.degrees(float(p['end_angle'])):.6f}",
                ])
            elif obj.kind == "LWPOLYLINE":
                verts = p.get("vertices", [])
                closed = 1 if p.get("closed", False) else 0
                lines.extend([
                    "0", "LWPOLYLINE", "8", target_layer,
                    "90", str(len(verts)), "70", str(closed),
                ])
                for v in verts:
                    pt = _apply_matrix4(transform, (float(v["X"]), float(v["Y"]), 0.0))
                    lines.extend(["10", f"{pt[0]:.6f}", "20", f"{pt[1]:.6f}", "42", f"{float(v.get('Bulge', 0.0)):.6f}"])

        lines.extend(["0", "ENDSEC", "0", "EOF"])
        with open(file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")


class CadTransaction:
    """AutoCAD-style Transaction: uncommitted changes are rolled back on close/dispose."""

    def __init__(self, db: CadDatabaseApi, read_only: bool = False) -> None:
        self.db = db
        self.read_only = read_only
        self._committed = False
        self._disposed = False
        self._snapshot = None if read_only else db._create_snapshot()

    def commit(self) -> None:
        if self._disposed:
            raise RuntimeError("Transaction already disposed.")
        self._committed = True
        self._snapshot = None
        if not self.read_only:
            self.db.doc.notify_doc_changed()

    def dispose(self) -> None:
        if self._disposed:
            return
        self._disposed = True
        if not self.read_only and not self._committed and self._snapshot is not None:
            self.db._restore_snapshot(self._snapshot)
            self._snapshot = None

    def __enter__(self) -> "CadTransaction":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.dispose()
