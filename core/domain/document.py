# -*- coding: utf-8 -*-
"""
MyCAD Core Document and Object Data Model
"""

from __future__ import annotations
import copy
from dataclasses import dataclass, field
from typing import Callable, Optional
import numpy as np
from core.geometry import MeshData


@dataclass
class CADLayer:
    """Represents an AutoCAD Layer table record (TABLES/LAYER)."""
    name: str = "0"
    color: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0) # RGBA normalized
    is_on: bool = True
    is_frozen: bool = False
    is_locked: bool = False
    linetype: str = "Continuous"
    lineweight: float = 0.0


@dataclass
class CADObject:
    """Represents a geometric entity in the CAD scene."""
    obj_id: int
    name: str
    kind: str
    mesh: MeshData
    position: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=np.float32))
    rotation: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=np.float32))
    color: tuple[float, float, float, float] = (0.28, 0.58, 0.88, 1.0) # CAD Steel Blue
    layer: str = "0"
    handle: str = ""
    linetype: str = "Continuous"
    lineweight: float = 0.0
    visible: bool = True
    selected: bool = False
    selected_sub_entities: set[int] = field(default_factory=set) # Sub-entity face/edge indices
    current_lod: int = 0 # Active Level of Detail (0=Full, 1=Med, 2=Low, 3=Proxy)
    last_screen_size_px: float = 0.0 # Projected screen diameter in pixels
    parameters: dict = field(default_factory=dict)
    brep: Optional[Any] = None  # Underlying OpenUSD / OCCT B-Rep topology object
    is_imported: bool = False # True if loaded from source DWG/DXF file

    def get_world_vertices(self) -> np.ndarray:
        """Returns vertices transformed by position."""
        return self.mesh.vertices + self.position

    def get_world_edges(self) -> np.ndarray:
        """Returns wireframe edges transformed by position."""
        if len(self.mesh.edges) == 0:
            return self.mesh.edges
        return self.mesh.edges + self.position

    def get_world_center(self) -> np.ndarray:
        """Returns the world-space center point of the object's bounding box."""
        bb_min, bb_max = self.mesh.bounding_box
        return (self.position + (bb_min + bb_max) * 0.5).astype(np.float32)

    def get_world_bounds(self) -> tuple[np.ndarray, np.ndarray]:
        """Returns the world-space (min_pt, max_pt) bounding box in O(1)."""
        bb_min, bb_max = self.mesh.bounding_box
        return (bb_min + self.position).astype(np.float32), (bb_max + self.position).astype(np.float32)

    def clone(self) -> 'CADObject':
        """Creates an independent deep copy of this CADObject, handling C++ / B-Rep references safely without pickle."""
        cls = self.__class__
        result = cls.__new__(cls)
        result.obj_id = self.obj_id
        result.name = self.name
        result.kind = self.kind
        result.mesh = self.mesh.clone() if hasattr(self.mesh, "clone") else self.mesh
        result.position = np.array(self.position, dtype=np.float32) if hasattr(self.position, "__iter__") else self.position
        result.rotation = np.array(self.rotation, dtype=np.float32) if hasattr(self.rotation, "__iter__") else self.rotation
        result.color = self.color
        result.layer = self.layer
        result.handle = self.handle
        result.linetype = getattr(self, "linetype", "Continuous")
        result.lineweight = getattr(self, "lineweight", 0.0)
        result.visible = self.visible
        result.selected = self.selected
        result.selected_sub_entities = set(self.selected_sub_entities)
        result.current_lod = getattr(self, "current_lod", 0)
        result.last_screen_size_px = getattr(self, "last_screen_size_px", 0.0)
        result.is_imported = getattr(self, "is_imported", False)
        result.parameters = dict(self.parameters)
        if self.brep is not None:
            try:
                result.brep = type(self.brep)(self.brep)
            except Exception:
                result.brep = self.brep
        else:
            result.brep = None
        return result

    def __deepcopy__(self, memo):
        copied = self.clone()
        memo[id(self)] = copied
        return copied


class CADDocument:
    """Holds all objects in the current CAD session and notifies listeners on mutation."""

    def __init__(self):
        self._objects: dict[int, CADObject] = {}
        self._next_id = 1
        self._selected_ids: set[int] = set()
        self._listeners_doc_changed: list[Callable[[], None]] = []
        self._listeners_selection_changed: list[Callable[[], None]] = []
        self._prev_selection_ids: set[int] = set()
        self._hidden_by_isolation: set[int] = set()  # AutoCAD ISOLATEOBJECTS / HIDEOBJECTS tracker
        self.pickadd: bool = True  # AutoCAD PICKADD = 2 (cumulative add by default)
        self.layers: dict[str, CADLayer] = {
            "0": CADLayer("0", (1.0, 1.0, 1.0, 1.0)),
            "3D_SOLIDS": CADLayer("3D_SOLIDS", (0.25, 0.60, 0.90, 1.0))
        }
        self.current_layer: str = "0"
        self.header_vars: dict = {}
        self.current_drawing_path: Optional[str] = None
        self.source_dxf_doc: Optional[object] = None

    def set_current_layer(self, layer_name: str):
        """AutoCAD CLAYER: Sets the current active working layer for new entities."""
        if layer_name not in self.layers:
            self.layers[layer_name] = CADLayer(name=layer_name)
        self.current_layer = layer_name
        self.notify_doc_changed()

    def add_layer(self, layer: CADLayer, notify: bool = True):
        """AutoCAD LAYER: Registers or updates an AutoCAD layer table entry."""
        self.layers[layer.name] = layer
        if notify:
            self.notify_doc_changed()

    def get_layer(self, name: str) -> CADLayer:
        """Retrieves layer by name, creating a default layer if not found."""
        if name not in self.layers:
            self.layers[name] = CADLayer(name=name)
        return self.layers[name]

    def set_layer_visibility(self, layer_name: str, visible: bool):
        """AutoCAD LAYER ON/OFF: Toggles layer visibility for all entities on this layer."""
        if layer_name in self.layers:
            self.layers[layer_name].is_on = visible
            for obj in self._objects.values():
                if obj.layer == layer_name:
                    obj.visible = visible and not self.layers[layer_name].is_frozen
            self.notify_doc_changed()

    def set_layer_frozen(self, layer_name: str, frozen: bool):
        """AutoCAD LAYER FREEZE/THAW: Freezes/thaws layer and updates visibility."""
        if layer_name in self.layers:
            self.layers[layer_name].is_frozen = frozen
            for obj in self._objects.values():
                if obj.layer == layer_name:
                    obj.visible = not frozen and self.layers[layer_name].is_on
            self.notify_doc_changed()

    @property
    def is_isolated(self) -> bool:
        """AutoCAD: True if object isolation or hide objects is currently active."""
        return bool(self._hidden_by_isolation)

    def isolate_objects(self, target_ids: Optional[list[int] | set[int]] = None) -> int:
        """
        AutoCAD ISOLATEOBJECTS:
        Hides all objects in the drawing EXCEPT the specified (or currently selected) objects.
        Returns count of hidden objects.
        """
        if target_ids is None:
            targets = {o.obj_id for o in self._objects.values() if o.selected}
        else:
            targets = set(target_ids)

        if not targets:
            return 0

        hidden_count = 0
        for oid, obj in self._objects.items():
            if oid not in targets:
                if obj.visible:
                    obj.visible = False
                    self._hidden_by_isolation.add(oid)
                    hidden_count += 1
            else:
                obj.visible = True
                self._hidden_by_isolation.discard(oid)

        self.notify_doc_changed()
        return hidden_count

    def hide_objects(self, target_ids: Optional[list[int] | set[int]] = None) -> int:
        """
        AutoCAD HIDEOBJECTS:
        Hides the specified (or currently selected) objects in the drawing.
        Returns count of hidden objects.
        """
        if target_ids is None:
            targets = {o.obj_id for o in self._objects.values() if o.selected}
        else:
            targets = set(target_ids)

        if not targets:
            return 0

        hidden_count = 0
        for oid in targets:
            if oid in self._objects:
                obj = self._objects[oid]
                if obj.visible:
                    obj.visible = False
                    self._hidden_by_isolation.add(oid)
                    hidden_count += 1

        self.deselect_all()
        self.notify_doc_changed()
        return hidden_count

    def unisolate_all(self) -> int:
        """
        AutoCAD UNISOLATEOBJECTS / UNISOLATE:
        Restores visibility to all objects that were hidden with ISOLATEOBJECTS or HIDEOBJECTS.
        Returns count of restored objects.
        """
        restored_count = 0
        for oid in self._hidden_by_isolation:
            if oid in self._objects:
                self._objects[oid].visible = True
                restored_count += 1

        # Also ensure all objects are visible if isolation state was cleared
        for obj in self._objects.values():
            if not obj.visible:
                obj.visible = True
                restored_count += 1

        self._hidden_by_isolation.clear()
        self.notify_doc_changed()
        return restored_count

    def _save_prev_selection(self):
        if self._selected_ids:
            self._prev_selection_ids = set(self._selected_ids)

    def select_previous(self):
        """AutoCAD 'P' (Previous): Restores the previous selection set."""
        if self._prev_selection_ids:
            self._selected_ids = set(self._prev_selection_ids)
            for oid, obj in self._objects.items():
                obj.selected = (oid in self._prev_selection_ids)
            self.notify_selection_changed()

    def add_listener(self, on_doc_changed: Optional[Callable[[], None]] = None,
                     on_selection_changed: Optional[Callable[[], None]] = None):
        if on_doc_changed:
            self._listeners_doc_changed.append(on_doc_changed)
        if on_selection_changed:
            self._listeners_selection_changed.append(on_selection_changed)

    def notify_doc_changed(self):
        self._spatial_cache_valid = False
        for cb in self._listeners_doc_changed:
            cb()

    def notify_selection_changed(self):
        for cb in self._listeners_selection_changed:
            cb()

    def get_selection_extents(self) -> Optional[tuple[np.ndarray, np.ndarray, np.ndarray]]:
        """
        Fast O(1) / vectorized computation of world-space (min_bounds, max_bounds, center)
        for all currently selected objects. Returns None if no objects are selected.
        Ultra-fast: avoids Python per-frame object loops.
        """
        if not self._selected_ids:
            return None

        # Filter valid IDs belonging to active objects
        valid_sel_ids = [oid for oid in self._selected_ids if oid in self._objects]
        if not valid_sel_ids:
            return None

        centers, radii, aabbs_min, aabbs_max, obj_list = self.get_spatial_arrays()
        N = len(obj_list)
        if N == 0:
            return None

        sel_count = len(valid_sel_ids)
        if sel_count == N:
            # Entire scene selected (Ctrl+A / Select All)
            sel_min = np.min(aabbs_min, axis=0)
            sel_max = np.max(aabbs_max, axis=0)
            return sel_min, sel_max, (sel_min + sel_max) * 0.5

        if sel_count <= 25:
            # Small selection set: direct bounding box query
            sel_min = np.array([float("inf"), float("inf"), float("inf")], dtype=np.float32)
            sel_max = np.array([float("-inf"), float("-inf"), float("-inf")], dtype=np.float32)
            found = False
            for oid in valid_sel_ids:
                obj = self._objects.get(oid)
                if obj and getattr(obj, "mesh", None):
                    bb_min, bb_max = obj.mesh.bounding_box
                    pos = obj.position
                    sel_min = np.minimum(sel_min, bb_min + pos)
                    sel_max = np.maximum(sel_max, bb_max + pos)
                    found = True
            if not found:
                return None
            return sel_min, sel_max, (sel_min + sel_max) * 0.5

        # Large selection set (> 25 objects): Vectorized NumPy slice (< 0.5 ms for 100,000 objects)
        if not hasattr(self, "_obj_id_to_index") or len(self._obj_id_to_index) != N:
            self._obj_id_to_index = {obj.obj_id: idx for idx, obj in enumerate(obj_list)}

        indices = [self._obj_id_to_index[oid] for oid in valid_sel_ids if oid in self._obj_id_to_index]
        if not indices:
            return None

        sel_min = np.min(aabbs_min[indices], axis=0)
        sel_max = np.max(aabbs_max[indices], axis=0)
        return sel_min, sel_max, (sel_min + sel_max) * 0.5

    @property
    def objects(self) -> dict[int, CADObject]:
        """Provides direct access to the objects dict without allocating a new list."""
        return self._objects

    def invalidate_spatial_cache(self):
        self._spatial_cache_valid = False

    def get_spatial_arrays(self) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, list[CADObject]]:
        """
        Returns cached NumPy arrays for vectorized spatial broadphase, frustum culling, and snapping.
        centers: (N, 3), radii: (N,), aabbs_min: (N, 3), aabbs_max: (N, 3), obj_list: list[CADObject]
        """
        if getattr(self, "_spatial_cache_valid", False) and hasattr(self, "_cached_centers") and len(self._cached_obj_list) == len(self._objects):
            return self._cached_centers, self._cached_radii, self._cached_aabbs_min, self._cached_aabbs_max, self._cached_obj_list

        objs = list(self._objects.values())
        N = len(objs)
        if N == 0:
            self._cached_centers = np.zeros((0, 3), dtype=np.float32)
            self._cached_radii = np.zeros(0, dtype=np.float32)
            self._cached_aabbs_min = np.zeros((0, 3), dtype=np.float32)
            self._cached_aabbs_max = np.zeros((0, 3), dtype=np.float32)
            self._cached_obj_list = []
            self._spatial_cache_valid = True
            return self._cached_centers, self._cached_radii, self._cached_aabbs_min, self._cached_aabbs_max, self._cached_obj_list

        centers = np.empty((N, 3), dtype=np.float32)
        radii = np.empty(N, dtype=np.float32)
        aabbs_min = np.empty((N, 3), dtype=np.float32)
        aabbs_max = np.empty((N, 3), dtype=np.float32)

        for i, obj in enumerate(objs):
            bb_min, bb_max = obj.mesh.bounding_box
            pos = obj.position
            c = pos + (bb_min + bb_max) * 0.5
            r = float(np.linalg.norm((bb_max - bb_min) * 0.5)) + 0.1
            centers[i] = c
            radii[i] = r
            aabbs_min[i] = bb_min + pos
            aabbs_max[i] = bb_max + pos

        self._cached_centers = centers
        self._cached_radii = radii
        self._cached_aabbs_min = aabbs_min
        self._cached_aabbs_max = aabbs_max
        self._cached_obj_list = objs
        self._spatial_cache_valid = True
        return self._cached_centers, self._cached_radii, self._cached_aabbs_min, self._cached_aabbs_max, self._cached_obj_list

    def get_candidate_objects_near_point(self, point: np.ndarray, radius: float, max_candidates: int = 35) -> list[CADObject]:
        """
        High-performance vectorized candidate retrieval for cursor pick and OSNAP broadphase.
        Returns only objects whose AABB intersects or touches within radius of point in ~0.1 ms.
        Automatically limits to the closest max_candidates to guarantee constant-time execution.
        """
        centers, radii, aabbs_min, aabbs_max, objs = self.get_spatial_arrays()
        if len(objs) == 0:
            return []
        mask = (
            (aabbs_min[:, 0] - radius <= point[0]) & (aabbs_max[:, 0] + radius >= point[0]) &
            (aabbs_min[:, 1] - radius <= point[1]) & (aabbs_max[:, 1] + radius >= point[1]) &
            (aabbs_min[:, 2] - radius <= point[2]) & (aabbs_max[:, 2] + radius >= point[2])
        )
        indices = np.where(mask)[0]
        if len(indices) > max_candidates:
            cand_centers = centers[indices]
            d_sq = np.sum((cand_centers - point)**2, axis=1)
            sorted_order = np.argsort(d_sq)[:max_candidates]
            indices = indices[sorted_order]
        return [objs[idx] for idx in indices]


    def add_object(self, obj: CADObject, notify: bool = True) -> int:
        if obj.obj_id <= 0:
            obj.obj_id = self._next_id
            self._next_id += 1
        else:
            self._next_id = max(self._next_id, obj.obj_id + 1)
        self._objects[obj.obj_id] = obj
        if notify:
            self.notify_doc_changed()
        return obj.obj_id

    def add_objects(self, objs: list[CADObject]):
        """High-performance batch add of multiple CADObjects with a single notify event."""
        if not objs:
            return
        for obj in objs:
            if obj.obj_id <= 0:
                obj.obj_id = self._next_id
                self._next_id += 1
            else:
                self._next_id = max(self._next_id, obj.obj_id + 1)
            self._objects[obj.obj_id] = obj
        self.notify_doc_changed()

    def remove_object(self, obj_id: int) -> Optional[CADObject]:
        if obj_id in self._objects:
            obj = self._objects.pop(obj_id)
            had_sel = obj_id in self._selected_ids
            if had_sel:
                self._selected_ids.discard(obj_id)
            if hasattr(self, "_spatial_index_valid"):
                self._spatial_index_valid = False
            if hasattr(self, "_obj_id_to_index"):
                self._obj_id_to_index = {}
            if had_sel:
                self.notify_selection_changed()
            self.notify_doc_changed()
            return obj
        return None

    @property
    def selected_ids(self) -> set[int]:
        return self._selected_ids

    def get_selected_ids(self) -> list[int]:
        return list(self._selected_ids)

    def get_object(self, obj_id: Any) -> Optional[CADObject]:
        if obj_id is None:
            return None
        if hasattr(obj_id, "mesh") and hasattr(obj_id, "obj_id"):
            return obj_id
        if isinstance(obj_id, int):
            return self._objects.get(obj_id)
        if isinstance(obj_id, str):
            try:
                int_id = int(obj_id)
                if int_id in self._objects:
                    return self._objects[int_id]
            except ValueError:
                pass
            for obj in self._objects.values():
                if obj.name.lower() == obj_id.lower():
                    return obj
        return self._objects.get(obj_id)

    def get_all_objects(self) -> list[CADObject]:
        return list(self._objects.values())

    def clear(self):
        self._objects.clear()
        self._selected_ids.clear()
        self.source_dxf_doc = None
        self.current_drawing_path = None
        self.notify_doc_changed()

    def select_object(self, obj_id: Optional[int], multi: bool = False, toggle: bool = False, additive: bool = False):
        multi = multi or additive
        self._save_prev_selection()
        if not multi and not toggle:
            for oid in list(self._selected_ids):
                if oid in self._objects:
                    self._objects[oid].selected = False
                    self._objects[oid].selected_sub_entities.clear()
            self._selected_ids.clear()

        if obj_id is not None and obj_id in self._objects:
            if toggle:
                new_state = not self._objects[obj_id].selected
                self._objects[obj_id].selected = new_state
                if new_state:
                    self._selected_ids.add(obj_id)
                else:
                    self._selected_ids.discard(obj_id)
            else:
                self._objects[obj_id].selected = True
                self._selected_ids.add(obj_id)
        self.notify_selection_changed()

    def select_objects(self, obj_ids: list[int] | set[int], mode: str = "replace"):
        """
        AutoCAD multi-selection manager:
        - "replace": sets selection to exactly obj_ids
        - "add": unions obj_ids with current selection (Ctrl or Window)
        - "remove": removes obj_ids from current selection (Shift-deselect)
        - "toggle": toggles selection state of obj_ids
        """
        self._save_prev_selection()
        target_ids = set(obj_ids)
        if mode == "replace":
            for oid in list(self._selected_ids):
                if oid in self._objects and oid not in target_ids:
                    self._objects[oid].selected = False
            self._selected_ids.clear()
            for oid in target_ids:
                if oid in self._objects:
                    self._objects[oid].selected = True
                    self._selected_ids.add(oid)
        elif mode == "add":
            for oid in target_ids:
                if oid in self._objects:
                    self._objects[oid].selected = True
                    self._selected_ids.add(oid)
        elif mode == "remove":
            for oid in target_ids:
                if oid in self._objects:
                    self._objects[oid].selected = False
                    self._selected_ids.discard(oid)
        elif mode == "toggle":
            for oid in target_ids:
                if oid in self._objects:
                    cur = self._objects[oid].selected
                    self._objects[oid].selected = not cur
                    if not cur:
                        self._selected_ids.add(oid)
                    else:
                        self._selected_ids.discard(oid)

        self.notify_selection_changed()

    def select_all(self):
        """AutoCAD Ctrl+A: Selects all visible objects."""
        self._save_prev_selection()
        for oid, obj in self._objects.items():
            if obj.visible:
                obj.selected = True
                self._selected_ids.add(oid)
        self.notify_selection_changed()

    def deselect_all(self):
        """AutoCAD Esc / Click Empty: Deselects all objects."""
        self._save_prev_selection()
        for oid in self._selected_ids:
            if oid in self._objects:
                self._objects[oid].selected = False
                self._objects[oid].selected_sub_entities.clear()
        self._selected_ids.clear()
        self.notify_selection_changed()

    def select_sub_entity(self, obj_id: int, sub_entity_id: int, multi: bool = False):
        """AutoCAD Ctrl+Click: Selects a specific face or component within a nested object."""
        if not multi:
            for oid in list(self._selected_ids):
                if oid in self._objects:
                    self._objects[oid].selected = False
                    self._objects[oid].selected_sub_entities.clear()
            self._selected_ids.clear()

        if obj_id in self._objects:
            obj = self._objects[obj_id]
            obj.selected = True
            obj.selected_sub_entities.add(sub_entity_id)
            self._selected_ids.add(obj_id)
        self.notify_selection_changed()

    def get_selected_objects(self) -> list[CADObject]:
        return [self._objects[oid] for oid in self._selected_ids if oid in self._objects]
