# -*- coding: utf-8 -*-
"""
MyCAD Multithreaded File Loading & Progressive Streaming Engine
Implements industry-standard CAD Multithreaded Architecture:
1. Worker Thread: Asynchronous DWG/DXF decoding, layer extraction, and entity tessellation
2. Chunk Streaming: Divides modelspace entities into independent chunks (e.g. 500-1000 entities)
3. Progressive Display: Streams chunks incrementally to the Main Thread so the viewport displays immediately
4. Cancellation & Generation ID: Prevents race conditions and memory leaks when opening drawings consecutively
5. Zero UI Stutter: Main UI thread remains 100% responsive (60+ FPS Zoom, Pan, Orbit during load)
"""

from __future__ import annotations
import os
import time
import math
from typing import Optional, List, Dict
import numpy as np
from PySide6 import QtCore

try:
    from core.document import CADDocument, CADObject, CADLayer
    from core.autocad_loader import AutoCADLoader, AutoCADLoadResult
except (ImportError, ValueError):
    from core.document import CADDocument, CADObject, CADLayer
    from core.autocad_loader import AutoCADLoader, AutoCADLoadResult


class CADBackgroundLoader(QtCore.QThread):
    """
    Asynchronous Worker Thread that parses DWG/DXF drawings and streams CADObjects
    in progressive chunks to the main thread via Qt Signals.
    """

    # Signals (Thread-safe communication with Main GUI Thread)
    sig_started = QtCore.Signal(str, int)                               # (filepath, generation_id)
    sig_layers_ready = QtCore.Signal(dict, int)                         # (loaded_layers_dict, generation_id)
    sig_chunk_ready = QtCore.Signal(list, int, int, float, int)         # (chunk_objects, chunk_idx, total_entities, progress_pct, generation_id)
    sig_progress = QtCore.Signal(str, float, int)                       # (status_text, progress_pct, generation_id)
    sig_finished = QtCore.Signal(AutoCADLoadResult, int)                # (load_result, generation_id)
    sig_error = QtCore.Signal(str, int)                                 # (error_message, generation_id)

    def __init__(self, filepath: str, generation_id: int = 1, chunk_size: int = 1000, parent: Optional[QtCore.QObject] = None):
        super().__init__(parent)
        self.filepath = os.path.abspath(filepath)
        self.generation_id = generation_id
        self.chunk_size = max(100, chunk_size)
        self._is_cancelled = False
        self._start_time = 0.0

    def cancel(self):
        """Signals worker to gracefully abort processing."""
        self._is_cancelled = True

    @property
    def is_cancelled(self) -> bool:
        return self._is_cancelled

    def run(self):
        """Worker thread entry point."""
        self._start_time = time.time()
        self.sig_started.emit(self.filepath, self.generation_id)

        if not os.path.exists(self.filepath):
            self.sig_error.emit(f"File not found: {self.filepath}", self.generation_id)
            return

        fname = os.path.basename(self.filepath)
        acad_ver = AutoCADLoader.detect_acad_version(self.filepath)
        ext = os.path.splitext(self.filepath)[1].lower()

        self.sig_progress.emit(f"Opening '{fname}' ({acad_ver})...", 5.0, self.generation_id)

        # 1. Parse / Convert DWG or DXF (CPU/IO bounded - releases GIL in subprocess/C)
        dxf_doc = None
        if ext == ".dwg":
            # Fast LibreDWG conversion
            dwg2dxf_bin = AutoCADLoader._get_dwg2dxf_exe()
            if dwg2dxf_bin:
                safe_dwg = None
                safe_dxf = None
                try:
                    import subprocess, tempfile, shutil, uuid
                    temp_dir = tempfile.gettempdir()
                    uid = uuid.uuid4().hex[:8]
                    safe_dwg = os.path.join(temp_dir, f"cad_bg_dwg_{uid}.dwg")
                    safe_dxf = os.path.join(temp_dir, f"cad_bg_dxf_{uid}.dxf")
                    shutil.copyfile(self.filepath, safe_dwg)

                    bin_dir = os.path.dirname(dwg2dxf_bin)
                    self.sig_progress.emit(f"Decoding DWG binary data '{fname}'...", 10.0, self.generation_id)
                    subprocess.run([dwg2dxf_bin, "-y", "-o", safe_dxf, safe_dwg],
                                   cwd=bin_dir, capture_output=True, timeout=60)
                    if os.path.exists(safe_dxf) and os.path.getsize(safe_dxf) > 0:
                        dxf_doc = AutoCADLoader._read_dxf_robust(safe_dxf)
                except Exception as ex:
                    print(f"Background DWG converter error: {ex}")
                    dxf_doc = None
                finally:
                    for p in (safe_dwg, safe_dxf):
                        if p and os.path.exists(p):
                            try:
                                os.remove(p)
                            except Exception:
                                pass

            # Fallback to ODA File Converter if installed
            if dxf_doc is None:
                try:
                    from ezdxf.addons import odafc
                    if odafc.is_installed():
                        dxf_doc = odafc.readfile(self.filepath)
                except Exception:
                    dxf_doc = None

            if dxf_doc is None:
                if self._is_cancelled:
                    return
                self.sig_error.emit(
                    f"Không thể đọc file nhị phân DWG ({acad_ver}). Hãy dùng lệnh DXFOUT trong AutoCAD để xuất file DXF.",
                    self.generation_id
                )
                return
        else:
            try:
                dxf_doc = AutoCADLoader._read_dxf_robust(self.filepath)
            except Exception as e:
                if self._is_cancelled:
                    return
                self.sig_error.emit(f"Lỗi đọc DXF: {e}", self.generation_id)
                return

        if self._is_cancelled:
            return

        # 2. Extract Layers Table
        self.sig_progress.emit("Reconstructing layer tables & styles...", 15.0, self.generation_id)
        loaded_layers: Dict[str, CADLayer] = {}
        layers_source = []
        if hasattr(dxf_doc, "tables") and dxf_doc.tables is not None and hasattr(dxf_doc.tables, "layers"):
            layers_source = dxf_doc.tables.layers
        elif hasattr(dxf_doc, "layers") and dxf_doc.layers is not None:
            try:
                layers_source = dxf_doc.layers
            except Exception:
                layers_source = []

        for l in layers_source:
            lname = l.dxf.name
            col = None
            if hasattr(l, "rgb") and l.rgb is not None:
                try:
                    rgb = l.rgb
                    col = (float(rgb[0]) / 255.0, float(rgb[1]) / 255.0, float(rgb[2]) / 255.0, 1.0)
                except Exception:
                    col = None
            if col is None and l.dxf.hasattr("true_color"):
                try:
                    tc = int(l.dxf.true_color)
                    col = (((tc >> 16) & 0xFF) / 255.0, ((tc >> 8) & 0xFF) / 255.0, (tc & 0xFF) / 255.0, 1.0)
                except Exception:
                    col = None
            aci = l.dxf.get("color", 7)
            if col is None:
                col = AutoCADLoader.aci_to_rgba(abs(aci))
            cad_layer = CADLayer(
                name=lname,
                color=col,
                is_on=(aci >= 0),
                is_frozen=bool(l.is_frozen()) if hasattr(l, "is_frozen") else False,
                is_locked=bool(l.is_locked()) if hasattr(l, "is_locked") else False,
                linetype=l.dxf.get("linetype", "Continuous"),
                lineweight=l.dxf.get("lineweight", 0.0)
            )
            loaded_layers[lname] = cad_layer

        if not loaded_layers or "0" not in loaded_layers:
            loaded_layers["0"] = CADLayer(name="0", color=(1.0, 1.0, 1.0, 1.0))

        # Notify main thread that layers are ready for display in Layers palette
        self.sig_layers_ready.emit(loaded_layers, self.generation_id)

        if self._is_cancelled:
            return

        # 3. Extract Modelspace Entities
        msp = dxf_doc.modelspace()
        all_entities = list(msp)
        total_count = len(all_entities)

        if total_count == 0:
            result = AutoCADLoadResult(
                success=True, filepath=self.filepath, acad_version=acad_ver,
                object_count=0, layer_count=len(loaded_layers),
                layers=list(loaded_layers.keys()), duration_sec=time.time() - self._start_time
            )
            self.sig_finished.emit(result, self.generation_id)
            return

        # 4. Chunk Processing & Progressive Streaming
        all_bb_mins: List[np.ndarray] = []
        all_bb_maxs: List[np.ndarray] = []
        total_objects_converted = 0

        num_chunks = int(math.ceil(total_count / self.chunk_size))

        for chunk_idx in range(num_chunks):
            if self._is_cancelled:
                return

            c_start = chunk_idx * self.chunk_size
            c_end = min(total_count, c_start + self.chunk_size)
            chunk_raw = all_entities[c_start:c_end]

            chunk_objs: List[CADObject] = []
            for entity in chunk_raw:
                try:
                    objs = AutoCADLoader._convert_entity(entity, loaded_layers, dxf_doc)
                    for obj in objs:
                        obj.is_imported = True
                        layer_obj = loaded_layers.get(obj.layer)
                        if layer_obj:
                            obj.visible = layer_obj.is_on and not layer_obj.is_frozen

                        if len(obj.mesh.vertices) > 0 or len(obj.mesh.edges) > 0:
                            bb_min, bb_max = obj.mesh.bounding_box
                            pos = obj.position
                            all_bb_mins.append(bb_min + pos)
                            all_bb_maxs.append(bb_max + pos)

                        chunk_objs.append(obj)
                except Exception:
                    pass

            total_objects_converted += len(chunk_objs)
            progress_pct = 20.0 + 78.0 * (c_end / total_count)

            # Stream this chunk immediately to Main Thread / Viewport
            self.sig_chunk_ready.emit(chunk_objs, chunk_idx, total_count, progress_pct, self.generation_id)
            self.sig_progress.emit(
                f"Loading: {progress_pct:.0f}% ({c_end:,}/{total_count:,} entities)",
                progress_pct, self.generation_id
            )

        if self._is_cancelled:
            return

        # 5. Finalize Drawing Extents
        if all_bb_mins:
            bounds_min = np.min(np.array(all_bb_mins, dtype=np.float32), axis=0)
            bounds_max = np.max(np.array(all_bb_maxs, dtype=np.float32), axis=0)
            ext_min = tuple(float(x) for x in bounds_min)
            ext_max = tuple(float(x) for x in bounds_max)
        else:
            ext_min = (0.0, 0.0, 0.0)
            ext_max = (100.0, 100.0, 100.0)

        duration = time.time() - self._start_time
        final_result = AutoCADLoadResult(
            success=True,
            filepath=self.filepath,
            acad_version=acad_ver,
            object_count=total_objects_converted,
            layer_count=len(loaded_layers),
            layers=list(loaded_layers.keys()),
            extents_min=ext_min,
            extents_max=ext_max,
            duration_sec=duration
        )

        self.sig_finished.emit(final_result, self.generation_id)
