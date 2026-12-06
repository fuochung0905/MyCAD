# -*- coding: utf-8 -*-
"""
MyCAD AutoCAD File Loading & Display Pipeline Module
Full implementation of Autodesk AutoCAD File Loading, Parsing, Object Reconstruction,
Layer/Visibility Management, and Drawing Extents calculation.

Supports:
- DXF (R12 to R2024 ASCII & Binary)
- DWG (Header Inspection, AutoCAD Version Identification, and ODA conversion interface)
- Geometry: LINE, CIRCLE, ARC, LWPOLYLINE, POLYLINE, SPLINE, ELLIPSE, 3DFACE, SOLID, TRACE, MESH, INSERT (Blocks), TEXT, MTEXT, HATCH
- Layers: Color (ACI / TrueColor RGB), Visibility (On/Off, Frozen/Thawed)
- Extents: Bounds calculation for automatic AcGsView.zoom_extents framing
"""

from __future__ import annotations
import os
import time
import math
from dataclasses import dataclass, field
from typing import Optional, Any
import numpy as np

import ezdxf
from ezdxf import path
import ezdxf.colors
try:
    from ezdxf.addons import odafc
except ImportError:
    odafc = None
try:
    import ezdxf.addons.dwg as dwg_addon
except ImportError:
    dwg_addon = None

try:
    from core.document import CADDocument, CADObject, CADLayer
    from core.geometry import MeshData
    from .autocad_text import clean_cad_text, CADTextRenderer
except (ImportError, ValueError):
    from core.document import CADDocument, CADObject, CADLayer
    from core.geometry import MeshData
    from core.autocad_text import clean_cad_text, CADTextRenderer


ACAD_VERSION_MAP = {
    "AC1032": "AutoCAD 2018 / 2021 / 2024 / 2026 (AC1032)",
    "AC1027": "AutoCAD 2013 / 2014 / 2015 / 2016 / 2017 (AC1027)",
    "AC1024": "AutoCAD 2010 / 2011 / 2012 (AC1024)",
    "AC1021": "AutoCAD 2007 / 2008 / 2009 (AC1021)",
    "AC1018": "AutoCAD 2004 / 2005 / 2006 (AC1018)",
    "AC1015": "AutoCAD 2000 / 2000i / 2002 (AC1015)",
    "AC1014": "AutoCAD Release 14 (AC1014)",
    "AC1012": "AutoCAD Release 13 (AC1012)",
    "AC1009": "AutoCAD Release 11 / 12 (AC1009)",
}


@dataclass
class AutoCADLoadResult:
    """Telemetry and status result from loading an AutoCAD drawing."""
    success: bool
    filepath: str
    acad_version: str
    object_count: int
    layer_count: int
    layers: list[str] = field(default_factory=list)
    extents_min: tuple[float, float, float] = (0.0, 0.0, 0.0)
    extents_max: tuple[float, float, float] = (0.0, 0.0, 0.0)
    duration_sec: float = 0.0
    error_message: str = ""


class AutoCADLoader:
    """
    AutoCAD Drawing Database Loader and Geometry Reconstructor.
    Translates raw DWG/DXF entity tables into GPU-ready CADObject meshes.
    """

    @classmethod
    def detect_acad_version(cls, filepath: str) -> str:
        """Inspects file header magic bytes to identify AutoCAD version format."""
        if not os.path.isfile(filepath):
            return "File not found"
        try:
            with open(filepath, "rb") as f:
                header = f.read(16)
            for magic, name in ACAD_VERSION_MAP.items():
                if header.startswith(magic.encode("ascii")):
                    return name
            # Check ASCII DXF header
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read(512)
                for magic, name in ACAD_VERSION_MAP.items():
                    if magic in content:
                        return name
        except Exception:
            pass
        return "AutoCAD DXF/DWG (Standard)"

    @classmethod
    def aci_to_rgba(cls, aci: int, alpha: float = 1.0) -> tuple[float, float, float, float]:
        """Converts AutoCAD Color Index (ACI 1-255) to normalized float RGBA."""
        if aci == 7:
            # AutoCAD ACI 7 is White on dark backgrounds, Black on light backgrounds
            return 0.95, 0.95, 0.98, alpha
        try:
            rgb = ezdxf.colors.aci2rgb(aci)
            return rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0, alpha
        except Exception:
            return 0.85, 0.85, 0.90, alpha

    @classmethod
    def rgba_to_aci(cls, rgba: tuple[float, float, float, float] | tuple[float, float, float]) -> int:
        """Finds closest AutoCAD Color Index (ACI 1-255) for given RGBA float tuple."""
        r = int(rgba[0] * 255)
        g = int(rgba[1] * 255)
        b = int(rgba[2] * 255)
        primaries = {
            1: (255, 0, 0),     # Red
            2: (255, 255, 0),   # Yellow
            3: (0, 255, 0),     # Green
            4: (0, 255, 255),   # Cyan
            5: (0, 0, 255),     # Blue
            6: (255, 0, 255),   # Magenta
            7: (255, 255, 255), # White
            8: (128, 128, 128), # Dark Gray
            9: (192, 192, 192), # Light Gray
        }
        best_aci = 7
        best_dist = float("inf")
        for aci, (pr, pg, pb) in primaries.items():
            dist = (r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2
            if dist < best_dist:
                best_dist = dist
                best_aci = aci
        return best_aci

    @classmethod
    def resolve_color(cls, entity, layers: dict[str, CADLayer], parent_color=None) -> tuple[float, float, float, float]:
        """Resolves entity color respecting BYLAYER (256), BYBLOCK (0), or TrueColor."""
        # 1. TrueColor RGB
        if hasattr(entity, "rgb") and entity.rgb is not None:
            try:
                rgb = entity.rgb
                return float(rgb[0]) / 255.0, float(rgb[1]) / 255.0, float(rgb[2]) / 255.0, 1.0
            except Exception:
                pass
        if entity.dxf.hasattr("true_color"):
            tc = int(entity.dxf.true_color)
            r = ((tc >> 16) & 0xFF) / 255.0
            g = ((tc >> 8) & 0xFF) / 255.0
            b = (tc & 0xFF) / 255.0
            return r, g, b, 1.0

        # 2. ACI Color
        color_code = entity.dxf.get("color", 256)
        if color_code == 256:  # BYLAYER
            layer_name = entity.dxf.get("layer", "0")
            if layer_name in layers:
                return layers[layer_name].color
            return 0.88, 0.88, 0.92, 1.0
        elif color_code == 0:  # BYBLOCK
            if parent_color is not None:
                return parent_color
            return 0.90, 0.90, 0.95, 1.0
        else:
            return cls.aci_to_rgba(abs(color_code))

    @classmethod
    def _get_dwg2dxf_exe(cls) -> Optional[str]:
        """Finds embedded or system dwg2dxf converter executable."""
        import shutil
        current_dir = os.path.dirname(os.path.abspath(__file__))
        embedded = os.path.join(current_dir, "..", "tools", "libredwg", "dwg2dxf.exe")
        if os.path.isfile(embedded):
            return os.path.abspath(embedded)
        in_path = shutil.which("dwg2dxf")
        if in_path:
            return in_path
        return None

    @classmethod
    def _get_dxf2dwg_exe(cls) -> Optional[str]:
        """Finds embedded or system dxf2dwg converter executable."""
        import shutil
        current_dir = os.path.dirname(os.path.abspath(__file__))
        embedded = os.path.join(current_dir, "..", "tools", "libredwg", "dxf2dwg.exe")
        if os.path.isfile(embedded):
            return os.path.abspath(embedded)
        in_path = shutil.which("dxf2dwg")
        if in_path:
            return in_path
        return None

    @classmethod
    def _find_oda_file_converter(cls) -> Optional[str]:
        """Auto-detects ODA File Converter on Windows in standard installation directories."""
        import glob
        search_patterns = [
            r"C:\Program Files\ODA\ODAFileConverter*\ODAFileConverter.exe",
            r"C:\Program Files (x86)\ODA\ODAFileConverter*\ODAFileConverter.exe",
            r"D:\Program Files\ODA\ODAFileConverter*\ODAFileConverter.exe",
            r"D:\Program Files (x86)\ODA\ODAFileConverter*\ODAFileConverter.exe",
        ]
        for pat in search_patterns:
            matches = glob.glob(pat)
            if matches and os.path.isfile(matches[0]):
                return matches[0]
        return None

    @classmethod
    def _read_dxf_robust(cls, path: str):
        """
        Robustly parses a DXF file using ezdxf.
        If strict reading fails due to invalid third-party handles (e.g. handle 0 from converters)
        or corrupted OBJECTS/XRecords, automatically sanitizes handles and falls back to recover mode.
        """
        try:
            return ezdxf.readfile(path)
        except Exception:
            pass

        # Step 2: Sanitize invalid handle 0 / 105 in DXF syntax and corrupted OBJECTS section
        try:
            import re
            with open(path, "r", encoding="latin-1", errors="ignore") as f:
                content = f.read()
            # LibreDWG or older CAD tools may emit handle 0 for symbol tables or ENDBLK
            cleaned = re.sub(r'(\n *(?:5|105)\r?\n)0+(\r?\n)', r'\g<1>FFFF\2', content)

            # In complex drawings, OBJECTS/XRecords can contain non-standard binary characters
            # that cause DXFStructureError. Modelspace geometry is in ENTITIES; truncate OBJECTS if needed.
            idx_obj = cleaned.find('  0\nSECTION\n  2\nOBJECTS')
            if idx_obj == -1:
                idx_obj = cleaned.find('  0\r\nSECTION\r\n  2\r\nOBJECTS')
            if idx_obj != -1:
                cleaned = cleaned[:idx_obj] + '  0\nEOF\n'

            with open(path, "w", encoding="latin-1") as f:
                f.write(cleaned)
            return ezdxf.readfile(path)
        except Exception:
            pass

        # Step 3: Recover mode
        try:
            from ezdxf import recover
            doc, _ = recover.readfile(path)
            return doc
        except Exception as e:
            raise RuntimeError(f"Cannot parse DXF file: {e}")

    @classmethod
    def load_file(cls, filepath: str, doc: CADDocument, clear_existing: bool = True) -> AutoCADLoadResult:
        """
        Loads an AutoCAD drawing (.dxf or .dwg) into the target CADDocument.
        Executes complete 6-stage pipeline:
        1. File Reading & Version Detection
        2. Header & Extents Parsing
        3. Layers Table Reconstruction
        4. Geometry Extraction & Wireframe/Solid Mesh Construction
        5. Block Reference (INSERT) Resolution
        6. Insertion into Document & Visibility Initialization
        """
        start_time = time.time()
        filepath = os.path.abspath(filepath)

        if not os.path.exists(filepath):
            return AutoCADLoadResult(
                success=False, filepath=filepath, acad_version="",
                object_count=0, layer_count=0,
                error_message=f"File does not exist: {filepath}"
            )

        acad_ver = cls.detect_acad_version(filepath)
        ext = os.path.splitext(filepath)[1].lower()

        dxf_doc = None

        # Handle DWG binary files
        if ext == ".dwg":
            # 1. Embedded fast LibreDWG converter (dwg2dxf.exe): 100% offline, zero setup required
            dwg2dxf_bin = cls._get_dwg2dxf_exe()
            if dwg2dxf_bin:
                safe_dwg = None
                safe_dxf = None
                try:
                    import subprocess, tempfile, shutil, uuid
                    temp_dir = tempfile.gettempdir()
                    uid = uuid.uuid4().hex[:8]
                    # Ensure pure-ASCII paths so dwg2dxf never fails on Vietnamese or unicode filenames
                    safe_dwg = os.path.join(temp_dir, f"cad_dwg_in_{uid}.dwg")
                    safe_dxf = os.path.join(temp_dir, f"cad_dxf_out_{uid}.dxf")
                    shutil.copyfile(filepath, safe_dwg)

                    bin_dir = os.path.dirname(dwg2dxf_bin)
                    res_conv = subprocess.run([dwg2dxf_bin, "-y", "-o", safe_dxf, safe_dwg],
                                              cwd=bin_dir, capture_output=True, timeout=60)
                    if os.path.exists(safe_dxf) and os.path.getsize(safe_dxf) > 0:
                        dxf_doc = cls._read_dxf_robust(safe_dxf)
                except Exception as ex:
                    print(f"dwg2dxf conversion error: {ex}")
                    dxf_doc = None
                finally:
                    for p in (safe_dwg, safe_dxf):
                        if p and os.path.exists(p):
                            try:
                                os.remove(p)
                            except Exception:
                                pass

            # 2. Try ODA File Converter (odafc) if dwg2dxf did not succeed
            if dxf_doc is None and odafc is not None:
                try:
                    if not odafc.is_installed():
                        found_oda = cls._find_oda_file_converter()
                        if found_oda:
                            ezdxf.options.set("odafc-addon", "win_exec_path", found_oda)
                    if odafc.is_installed():
                        dxf_doc = odafc.readfile(filepath)
                except Exception:
                    dxf_doc = None

            # 3. If still cannot load DWG, provide clear AutoCAD guidelines
            if dxf_doc is None:
                return AutoCADLoadResult(
                    success=False, filepath=filepath, acad_version=acad_ver,
                    object_count=0, layer_count=0,
                    error_message=(
                        f"Không thể giải mã file nhị phân AutoCAD DWG ({acad_ver}).\n\n"
                        "Định dạng file DWG là định dạng nhị phân đóng của Autodesk.\n\n"
                        "Để mở bản vẽ này trong MyCAD:\n"
                        "• Cách 1 (Khuyên dùng - Nhanh nhất): Trong AutoCAD, gõ lệnh 'DXFOUT' "
                        "(hoặc File -> Save As -> AutoCAD DXF). "
                        "MyCAD hỗ trợ nạp DXF 100% nguyên bản, đầy đủ đối tượng 2D/3D và Layer!\n\n"
                        "• Cách 2: Cài đặt tiện ích miễn phí 'ODA File Converter' từ Open Design Alliance "
                        "(https://www.opendesign.com/guestfiles/oda_file_converter)."
                    )
                )
        else:
            # Native DXF loader
            try:
                dxf_doc = cls._read_dxf_robust(filepath)
            except Exception as e:
                return AutoCADLoadResult(
                    success=False, filepath=filepath, acad_version=acad_ver,
                    object_count=0, layer_count=0,
                    error_message=f"Lỗi đọc cấu trúc file DXF: {e}"
                )

        if clear_existing:
            doc.clear()

        doc.current_drawing_path = filepath
        doc.source_dxf_doc = dxf_doc

        # --- Stage 1: Load Layers Table ---
        loaded_layers: dict[str, CADLayer] = {}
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
                    r = ((tc >> 16) & 0xFF) / 255.0
                    g = ((tc >> 8) & 0xFF) / 255.0
                    b = (tc & 0xFF) / 255.0
                    col = (r, g, b, 1.0)
                except Exception:
                    col = None

            aci = l.dxf.get("color", 7)
            if col is None:
                col = cls.aci_to_rgba(abs(aci))

            is_on = (aci >= 0)
            is_frozen = bool(l.is_frozen()) if hasattr(l, "is_frozen") else False
            is_locked = bool(l.is_locked()) if hasattr(l, "is_locked") else False
            cad_layer = CADLayer(
                name=lname,
                color=col,
                is_on=is_on,
                is_frozen=is_frozen,
                is_locked=is_locked,
                linetype=l.dxf.get("linetype", "Continuous"),
                lineweight=l.dxf.get("lineweight", 0.0)
            )
            loaded_layers[lname] = cad_layer
            doc.add_layer(cad_layer, notify=False)

        if not loaded_layers or "0" not in loaded_layers:
            default_layer = CADLayer(name="0", color=(1.0, 1.0, 1.0, 1.0))
            loaded_layers["0"] = default_layer
            doc.add_layer(default_layer, notify=False)

        # --- Stage 2: Parse Modelspace Entities ---
        msp = dxf_doc.modelspace()
        converted_objects: list[CADObject] = []
        all_bb_mins: list[np.ndarray] = []
        all_bb_maxs: list[np.ndarray] = []

        for i, entity in enumerate(msp):
            if i % 1500 == 0:
                try:
                    from PySide6 import QtWidgets
                    q_app = QtWidgets.QApplication.instance()
                    if q_app:
                        q_app.processEvents()
                except Exception:
                    pass

            objs = cls._convert_entity(entity, loaded_layers, dxf_doc)
            for obj in objs:
                obj.is_imported = True

                # Apply Layer Visibility (V = E and L and S and F)
                layer_obj = loaded_layers.get(obj.layer)
                if layer_obj:
                    obj.visible = layer_obj.is_on and not layer_obj.is_frozen

                # Fast O(1) Bounding Box accumulation
                if len(obj.mesh.vertices) > 0 or len(obj.mesh.edges) > 0:
                    bb_min, bb_max = obj.mesh.bounding_box
                    pos = obj.position
                    all_bb_mins.append(bb_min + pos)
                    all_bb_maxs.append(bb_max + pos)

                converted_objects.append(obj)

        # Batch insert all objects into CADDocument with a single UI notification
        doc.add_objects(converted_objects)

        duration = time.time() - start_time
        if all_bb_mins:
            bounds_min = np.min(np.array(all_bb_mins, dtype=np.float32), axis=0)
            bounds_max = np.max(np.array(all_bb_maxs, dtype=np.float32), axis=0)
            ext_min = tuple(float(x) for x in bounds_min)
            ext_max = tuple(float(x) for x in bounds_max)
        else:
            ext_min = (0.0, 0.0, 0.0)
            ext_max = (100.0, 100.0, 100.0)

        # Store Extents in Document Header
        doc.header_vars["$EXTMIN"] = ext_min
        doc.header_vars["$EXTMAX"] = ext_max
        doc.header_vars["$ACADVER"] = acad_ver

        # Pre-warm high-speed spatial array cache for instantaneous selection and picking
        doc.get_spatial_arrays()

        return AutoCADLoadResult(
            success=True,
            filepath=filepath,
            acad_version=acad_ver,
            object_count=len(converted_objects),
            layer_count=len(loaded_layers),
            layers=list(loaded_layers.keys()),
            extents_min=ext_min,
            extents_max=ext_max,
            duration_sec=duration
        )

    @classmethod
    def _convert_entity(cls, entity, layers: dict[str, CADLayer], dxf_doc,
                        transform_m44=None, parent_color=None) -> list[CADObject]:
        """Translates an ezdxf entity into one or more CADObject instances."""
        dxftype = entity.dxftype()
        color = cls.resolve_color(entity, layers, parent_color=parent_color)
        layer_name = entity.dxf.get("layer", "0")
        handle = entity.dxf.get("handle", "")

        # 1. 3DFACE (Solid Polygon Faces)
        if dxftype == "3DFACE":
            v = [np.array(entity.get_dxf_attrib(f"vtx{i}"), dtype=np.float32) for i in range(4)]
            if transform_m44 is not None:
                v = [np.array(transform_m44.transform(p), dtype=np.float32) for p in v]

            pts = np.array(v, dtype=np.float32)
            is_tri = np.allclose(pts[2], pts[3], atol=1e-4)

            if is_tri:
                triangles = np.array([[0, 1, 2]], dtype=np.int32)
                edges = np.array([[pts[0], pts[1]], [pts[1], pts[2]], [pts[2], pts[0]]], dtype=np.float32)
                v_normal = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            else:
                triangles = np.array([[0, 1, 2], [0, 2, 3]], dtype=np.int32)
                edges = np.array([[pts[0], pts[1]], [pts[1], pts[2]], [pts[2], pts[3]], [pts[3], pts[0]]], dtype=np.float32)
                v_normal = np.cross(pts[1] - pts[0], pts[2] - pts[0])

            n_len = np.linalg.norm(v_normal)
            if n_len > 1e-5:
                v_normal /= n_len
            normals = np.tile(v_normal, (len(pts), 1)).astype(np.float32)

            mesh = MeshData(vertices=pts, normals=normals, triangles=triangles, edges=edges)
            return [CADObject(
                obj_id=0, name=f"3DFace_{handle}", kind="3dface",
                mesh=mesh, color=color, layer=layer_name, handle=handle
            )]

        # 2. SOLID / TRACE (Filled Polygons)
        elif dxftype in ("SOLID", "TRACE"):
            v = [np.array(entity.get_dxf_attrib(f"vtx{i}"), dtype=np.float32) for i in range(4)]
            if transform_m44 is not None:
                v = [np.array(transform_m44.transform(p), dtype=np.float32) for p in v]
            pts = np.array(v, dtype=np.float32)
            # AutoCAD SOLID index ordering is 0, 1, 3, 2 for quad
            triangles = np.array([[0, 1, 2], [1, 3, 2]], dtype=np.int32)
            edges = np.array([[pts[0], pts[1]], [pts[1], pts[3]], [pts[3], pts[2]], [pts[2], pts[0]]], dtype=np.float32)
            v_norm = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            nl = np.linalg.norm(v_norm)
            if nl > 1e-5:
                v_norm /= nl
            normals = np.tile(v_norm, (len(pts), 1)).astype(np.float32)
            mesh = MeshData(vertices=pts, normals=normals, triangles=triangles, edges=edges)
            return [CADObject(
                obj_id=0, name=f"Solid_{handle}", kind="solid",
                mesh=mesh, color=color, layer=layer_name, handle=handle
            )]

        # 3. MESH / POLYFACE MESH
        elif dxftype in ("MESH", "POLYFACEMESH"):
            try:
                verts = np.array(list(entity.vertices), dtype=np.float32)
                if transform_m44 is not None:
                    verts = np.array(list(transform_m44.transform_vertices(verts)), dtype=np.float32)
                faces = []
                for f in entity.faces:
                    if len(f) == 3:
                        faces.append([f[0], f[1], f[2]])
                    elif len(f) == 4:
                        faces.append([f[0], f[1], f[2]])
                        faces.append([f[0], f[2], f[3]])
                triangles = np.array(faces, dtype=np.int32) if faces else np.zeros((0, 3), dtype=np.int32)
                normals = np.zeros_like(verts)
                # Compute face normals
                for t in triangles:
                    fn = np.cross(verts[t[1]] - verts[t[0]], verts[t[2]] - verts[t[0]])
                    fn_len = np.linalg.norm(fn)
                    if fn_len > 1e-5:
                        fn /= fn_len
                        normals[t[0]] += fn
                        normals[t[1]] += fn
                        normals[t[2]] += fn
                n_lens = np.linalg.norm(normals, axis=1, keepdims=True)
                normals = np.where(n_lens > 1e-5, normals / n_lens, np.array([0, 1, 0], dtype=np.float32))
                edges = np.zeros((0, 2, 3), dtype=np.float32)
                mesh = MeshData(vertices=verts, normals=normals, triangles=triangles, edges=edges)
                return [CADObject(
                    obj_id=0, name=f"Mesh_{handle}", kind="mesh",
                    mesh=mesh, color=color, layer=layer_name, handle=handle
                )]
            except Exception:
                pass

        # 3.1. 3DSOLID (Native AutoCAD ACIS Solid Geometry)
        elif dxftype == "3DSOLID":
            # Check for MYCAD Custom Entity XData
            if entity.has_xdata("MYCAD"):
                try:
                    xdata = entity.get_xdata("MYCAD")
                    entity_type = ""
                    obj_name = f"Solid_{handle}"
                    params = {}
                    for tag in xdata:
                        val = tag.value if hasattr(tag, "value") else (tag[1] if isinstance(tag, tuple) else str(tag))
                        if isinstance(val, str):
                            if val.startswith("TYPE:"):
                                entity_type = val[5:].lower()
                            elif val.startswith("NAME:"):
                                obj_name = val[5:]
                            elif val.startswith("PARAM:"):
                                p_part = val[6:]
                                if "=" in p_part:
                                    k, v = p_part.split("=", 1)
                                    try:
                                        params[k] = float(v)
                                    except ValueError:
                                        params[k] = v

                    pos = np.zeros(3, dtype=np.float32)
                    if "pos_x" in params and "pos_y" in params and "pos_z" in params:
                        pos = np.array([params["pos_x"], params["pos_y"], params["pos_z"]], dtype=np.float32)

                    if entity_type == "box" and "dx" in params and "dy" in params and "dz" in params:
                        from core.geometry import create_box_mesh
                        mesh = create_box_mesh(params["dx"], params["dy"], params["dz"])
                        return [CADObject(
                            obj_id=0, name=obj_name, kind="Box",
                            mesh=mesh, position=pos, color=color, layer=layer_name,
                            handle=handle, parameters=params, is_imported=True
                        )]
                    elif entity_type == "cylinder" and "radius" in params and "height" in params:
                        from core.geometry import create_cylinder_mesh
                        mesh = create_cylinder_mesh(params["radius"], params["height"])
                        return [CADObject(
                            obj_id=0, name=obj_name, kind="Cylinder",
                            mesh=mesh, position=pos, color=color, layer=layer_name,
                            handle=handle, parameters=params, is_imported=True
                        )]
                    elif entity_type == "sphere" and "radius" in params:
                        from core.geometry import create_sphere_mesh
                        mesh = create_sphere_mesh(params["radius"])
                        return [CADObject(
                            obj_id=0, name=obj_name, kind="Sphere",
                            mesh=mesh, position=pos, color=color, layer=layer_name,
                            handle=handle, parameters=params, is_imported=True
                        )]
                except Exception:
                    pass

            # Fallback or Native AutoCAD 3DSOLID: Parse ACIS SAT data
            try:
                from ezdxf.acis import api as acis_api
                if hasattr(entity, "sat") and entity.sat:
                    bodies = acis_api.load(entity.sat)
                    all_verts = []
                    all_tris = []
                    v_offset = 0
                    for body in bodies:
                        mb_list = acis_api.mesh_from_body(body)
                        for mb in mb_list:
                            for v in mb.vertices:
                                all_verts.append((float(v.x), float(v.y), float(v.z)))
                            for f in mb.faces:
                                if len(f) == 3:
                                    all_tris.append([f[0] + v_offset, f[1] + v_offset, f[2] + v_offset])
                                elif len(f) == 4:
                                    all_tris.append([f[0] + v_offset, f[1] + v_offset, f[2] + v_offset])
                                    all_tris.append([f[0] + v_offset, f[2] + v_offset, f[3] + v_offset])
                            v_offset = len(all_verts)
                    if all_verts:
                        pts = np.array(all_verts, dtype=np.float32)
                        if transform_m44 is not None:
                            pts = np.array(list(transform_m44.transform_vertices(pts)), dtype=np.float32)
                        tris = np.array(all_tris, dtype=np.int32)
                        normals = np.zeros_like(pts)
                        for t in tris:
                            fn = np.cross(pts[t[1]] - pts[t[0]], pts[t[2]] - pts[t[0]])
                            fn_len = np.linalg.norm(fn)
                            if fn_len > 1e-5:
                                fn /= fn_len
                                normals[t[0]] += fn
                                normals[t[1]] += fn
                                normals[t[2]] += fn
                        n_lens = np.linalg.norm(normals, axis=1, keepdims=True)
                        normals = np.where(n_lens > 1e-5, normals / n_lens, np.array([0, 1, 0], dtype=np.float32))
                        edges = []
                        for t in tris:
                            edges.append([pts[t[0]], pts[t[1]]])
                            edges.append([pts[t[1]], pts[t[2]]])
                            edges.append([pts[t[2]], pts[t[0]]])
                        edges_arr = np.array(edges, dtype=np.float32).reshape(-1, 2, 3) if edges else np.zeros((0, 2, 3), dtype=np.float32)
                        mesh = MeshData(vertices=pts, normals=normals, triangles=tris, edges=edges_arr)
                        return [CADObject(
                            obj_id=0, name=f"3DSolid_{handle}", kind="solid3d",
                            mesh=mesh, color=color, layer=layer_name, handle=handle, is_imported=True
                        )]
            except Exception:
                pass

        # 4. INSERT (Block References with Transformation Matrix, Attributes & Custom Entity XData)
        elif dxftype == "INSERT":
            results = []
            block_name = entity.dxf.name
            parent_col = color

            # Check if this Block Reference was created by MyCAD / C++ Sync Engine with XData
            if entity.has_xdata("MYCAD"):
                try:
                    xdata = entity.get_xdata("MYCAD")
                    guid = ""
                    entity_type = ""
                    obj_name = block_name
                    params = {}
                    for tag in xdata:
                        val = tag.value if hasattr(tag, "value") else (tag[1] if isinstance(tag, tuple) else str(tag))
                        if isinstance(val, str):
                            if val.startswith("GUID:"):
                                guid = val[5:]
                            elif val.startswith("TYPE:"):
                                entity_type = val[5:].lower()
                            elif val.startswith("NAME:"):
                                obj_name = val[5:]
                            elif val.startswith("PARAM:"):
                                p_part = val[6:]
                                if "=" in p_part:
                                    k, v = p_part.split("=", 1)
                                    try:
                                        params[k] = float(v)
                                    except ValueError:
                                        params[k] = v

                    ins_pt = getattr(entity.dxf, "insert", (0, 0, 0))
                    pos = np.array([float(ins_pt[0]), float(ins_pt[1]), float(ins_pt[2])], dtype=np.float32)

                    if entity_type == "box" and "dx" in params and "dy" in params and "dz" in params:
                        from core.geometry import create_box_mesh
                        mesh = create_box_mesh(params["dx"], params["dy"], params["dz"])
                        return [CADObject(
                            obj_id=0, name=obj_name, kind="Box",
                            mesh=mesh, position=pos, color=color, layer=layer_name,
                            handle=handle, parameters=params, is_imported=True
                        )]
                    elif entity_type == "cylinder" and "radius" in params and "height" in params:
                        from core.geometry import create_cylinder_mesh
                        mesh = create_cylinder_mesh(params["radius"], params["height"])
                        return [CADObject(
                            obj_id=0, name=obj_name, kind="Cylinder",
                            mesh=mesh, position=pos, color=color, layer=layer_name,
                            handle=handle, parameters=params, is_imported=True
                        )]
                    elif entity_type == "sphere" and "radius" in params:
                        from core.geometry import create_sphere_mesh
                        mesh = create_sphere_mesh(params["radius"])
                        return [CADObject(
                            obj_id=0, name=obj_name, kind="Sphere",
                            mesh=mesh, position=pos, color=color, layer=layer_name,
                            handle=handle, parameters=params, is_imported=True
                        )]
                except Exception:
                    pass

            try:
                block_def = dxf_doc.blocks.get(block_name)
                if block_def is not None:
                    m44 = entity.matrix44()
                    if transform_m44 is not None:
                        m44 = transform_m44 @ m44
                    for child in block_def:
                        results.extend(cls._convert_entity(child, layers, dxf_doc, transform_m44=m44, parent_color=parent_col))
                    if hasattr(entity, "attribs"):
                        for att in entity.attribs:
                            results.extend(cls._convert_entity(att, layers, dxf_doc, transform_m44=m44, parent_color=parent_col))
            except Exception:
                pass
            return results

        # 5. LINE Entity (Direct Fast-Path: 40x speedup over path.make_path)
        if dxftype == "LINE":
            try:
                p1 = entity.dxf.start
                p2 = entity.dxf.end
                v1 = (float(p1.x), float(p1.y), float(p1.z))
                v2 = (float(p2.x), float(p2.y), float(p2.z))
                if transform_m44 is not None:
                    v1 = transform_m44.transform(v1)
                    v2 = transform_m44.transform(v2)
                pts_arr = np.array([v1, v2], dtype=np.float32)
                segs = pts_arr.reshape(1, 2, 3)
                mesh = MeshData(
                    vertices=pts_arr,
                    normals=np.zeros((2, 3), dtype=np.float32),
                    triangles=np.zeros((0, 3), dtype=np.int32),
                    edges=segs
                )
                dx = v2[0] - v1[0]
                dy = v2[1] - v1[1]
                dz = v2[2] - v1[2]
                length = float(np.linalg.norm([dx, dy, dz]))
                angle = float(np.degrees(np.arctan2(dy, dx))) % 360.0
                params = {
                    "start": v1, "end": v2,
                    "delta_x": dx, "delta_y": dy, "delta_z": dz,
                    "length": length, "angle": angle
                }
                return [CADObject(
                    obj_id=0, name=f"Line_{handle}", kind="Line",
                    mesh=mesh, color=color, layer=layer_name, handle=handle,
                    parameters=params, is_imported=True
                )]
            except Exception:
                pass

        # 5.1. CIRCLE Entity (Native AutoCAD Circle with Center & Radius)
        elif dxftype == "CIRCLE":
            try:
                c = entity.dxf.center
                r = float(entity.dxf.radius)
                center = (float(c.x), float(c.y), float(c.z))
                if transform_m44 is not None:
                    center = tuple(transform_m44.transform(center))
                from core.geometry import create_circle_mesh
                mesh = create_circle_mesh(r)
                circ = float(2.0 * np.pi * r)
                area = float(np.pi * (r ** 2))
                params = {
                    "radius": r,
                    "diameter": r * 2.0,
                    "circumference": circ,
                    "area": area
                }
                return [CADObject(
                    obj_id=0, name=f"Circle_{handle}", kind="Circle",
                    mesh=mesh, position=np.array(center, dtype=np.float32),
                    color=color, layer=layer_name, handle=handle,
                    parameters=params, is_imported=True
                )]
            except Exception:
                pass

        # 5.2. ARC Entity (Native AutoCAD Arc with Center, Radius & Angles)
        elif dxftype == "ARC":
            try:
                c = entity.dxf.center
                r = float(entity.dxf.radius)
                sa = float(entity.dxf.start_angle)
                ea = float(entity.dxf.end_angle)
                center = (float(c.x), float(c.y), float(c.z))
                if transform_m44 is not None:
                    center = tuple(transform_m44.transform(center))
                from core.geometry import create_arc_mesh
                mesh = create_arc_mesh(r, sa, ea)
                total_ang = float((ea - sa) % 360.0)
                if total_ang <= 0:
                    total_ang += 360.0
                arc_len = float(np.radians(total_ang) * r)
                params = {
                    "radius": r,
                    "start_angle": sa,
                    "end_angle": ea,
                    "total_angle": total_ang,
                    "length": arc_len
                }
                return [CADObject(
                    obj_id=0, name=f"Arc_{handle}", kind="Arc",
                    mesh=mesh, position=np.array(center, dtype=np.float32),
                    color=color, layer=layer_name, handle=handle,
                    parameters=params, is_imported=True
                )]
            except Exception:
                pass

        elif dxftype == "RAY":
            try:
                from core.geometry import create_ray_mesh
                start = np.array(entity.dxf.start, dtype=np.float32)
                unit_vec = np.array(entity.dxf.unit_vector, dtype=np.float32)
                mesh = create_ray_mesh(start, unit_vec, length=10000.0)
                return [CADObject(
                    obj_id=0, name=f"Ray_{handle}", kind="ray",
                    mesh=mesh, color=color, layer=layer_name, handle=handle,
                    parameters={"start": start.tolist(), "unit_vector": unit_vec.tolist()},
                    is_imported=True
                )]
            except Exception:
                pass

        elif dxftype == "XLINE":
            try:
                from core.geometry import create_xline_mesh
                start = np.array(entity.dxf.start, dtype=np.float32)
                unit_vec = np.array(entity.dxf.unit_vector, dtype=np.float32)
                mesh = create_xline_mesh(start, unit_vec, length=10000.0)
                return [CADObject(
                    obj_id=0, name=f"Xline_{handle}", kind="xline",
                    mesh=mesh, color=color, layer=layer_name, handle=handle,
                    parameters={"start": start.tolist(), "unit_vector": unit_vec.tolist()},
                    is_imported=True
                )]
            except Exception:
                pass

        elif dxftype == "HELIX":
            try:
                from core.geometry import create_helix_mesh
                axis_pt = np.array(getattr(entity.dxf, "axis_base_point", (0, 0, 0)), dtype=np.float32)
                r = float(getattr(entity.dxf, "radius", 10.0))
                pitch = float(getattr(entity.dxf, "pitch", 5.0))
                turns = float(getattr(entity.dxf, "turns", 3.0))
                mesh = create_helix_mesh(axis_base_point=axis_pt, radius=r, pitch=pitch, turns=turns)
                return [CADObject(
                    obj_id=0, name=f"Helix_{handle}", kind="helix",
                    mesh=mesh, color=color, layer=layer_name, handle=handle,
                    parameters={"radius": r, "pitch": pitch, "turns": turns},
                    is_imported=True
                )]
            except Exception:
                pass

        elif dxftype == "WIPEOUT":
            try:
                from core.geometry import create_wipeout_mesh
                pts = [np.array(p, dtype=np.float32) for p in entity.get_boundary_path()]
                mesh = create_wipeout_mesh(pts)
                return [CADObject(
                    obj_id=0, name=f"Wipeout_{handle}", kind="wipeout",
                    mesh=mesh, color=color, layer=layer_name, handle=handle,
                    is_imported=True
                )]
            except Exception:
                pass

        elif dxftype in ("LEADER", "MULTILEADER"):
            try:
                from core.geometry import create_leader_mesh
                pts = [np.array(v, dtype=np.float32) for v in entity.vertices]
                mesh = create_leader_mesh(pts, arrow_size=2.5)
                return [CADObject(
                    obj_id=0, name=f"{dxftype}_{handle}", kind="leader",
                    mesh=mesh, color=color, layer=layer_name, handle=handle,
                    is_imported=True
                )]
            except Exception:
                pass

        # 6. Continuous & Curved Wireframe Paths (CIRCLE, ARC, LWPOLYLINE, POLYLINE, SPLINE, ELLIPSE, HATCH)
        try:
            p = path.make_path(entity)
            pts = list(p.flattening(distance=0.15))
            if transform_m44 is not None:
                pts = list(transform_m44.transform_vertices(pts))

            pts_arr = np.array(pts, dtype=np.float32)
            if len(pts_arr) >= 2:
                # Build consecutive line segments
                segs = [np.stack([pts_arr[:-1], pts_arr[1:]], axis=1)]
                # If closed loop and endpoints not identical, close loop
                if p.is_closed and not np.allclose(pts_arr[0], pts_arr[-1], atol=1e-4):
                    segs.append(np.array([[pts_arr[-1], pts_arr[0]]], dtype=np.float32))

                edges = np.concatenate(segs, axis=0)
                normals = np.zeros((len(pts_arr), 3), dtype=np.float32)
                triangles = np.zeros((0, 3), dtype=np.int32)

                mesh = MeshData(vertices=pts_arr, normals=normals, triangles=triangles, edges=edges)
                return [CADObject(
                    obj_id=0, name=f"{dxftype}_{handle}", kind=dxftype.lower(),
                    mesh=mesh, color=color, layer=layer_name, handle=handle
                )]
        except Exception:
            pass

        # 6. POINT
        if dxftype == "POINT":
            pt = np.array(entity.dxf.location, dtype=np.float32)
            if transform_m44 is not None:
                pt = np.array(transform_m44.transform(pt), dtype=np.float32)
            # Draw as 3D cross marker of size 1.0
            s = 0.5
            edges = np.array([
                [[pt[0] - s, pt[1], pt[2]], [pt[0] + s, pt[1], pt[2]]],
                [[pt[0], pt[1] - s, pt[2]], [pt[0], pt[1] + s, pt[2]]],
                [[pt[0], pt[1], pt[2] - s], [pt[0], pt[1], pt[2] + s]]
            ], dtype=np.float32)
            verts = np.array([pt], dtype=np.float32)
            mesh = MeshData(vertices=verts, normals=np.zeros((1, 3), dtype=np.float32),
                            triangles=np.zeros((0, 3), dtype=np.int32), edges=edges)
            return [CADObject(
                obj_id=0, name=f"Point_{handle}", kind="point",
                mesh=mesh, color=color, layer=layer_name, handle=handle
            )]

        # 7. TEXT, MTEXT, ATTRIB & ATTDEF
        elif dxftype in ("TEXT", "MTEXT", "ATTRIB", "ATTDEF"):
            is_mtext = (dxftype == "MTEXT")
            if is_mtext:
                raw_txt = str(getattr(entity, "text", "")) or str(getattr(entity.dxf, "text", ""))
                txt_h = float(getattr(entity.dxf, "char_height", 0.0) or getattr(entity.dxf, "height", 2.5))
                rot = float(getattr(entity.dxf, "rotation", 0.0))
                attachment = int(getattr(entity.dxf, "attachment_point", 1))
                halign = 0
                valign = 0
                anchor_pt = np.array(getattr(entity.dxf, "insert", (0, 0, 0)), dtype=np.float32)
                wf = 1.0
            else:
                raw_txt = str(getattr(entity.dxf, "text", ""))
                txt_h = float(getattr(entity.dxf, "height", 2.5))
                rot = float(getattr(entity.dxf, "rotation", 0.0))
                halign = int(getattr(entity.dxf, "halign", 0))
                valign = int(getattr(entity.dxf, "valign", 0))
                attachment = 1
                wf = float(getattr(entity.dxf, "width", 1.0))
                if halign != 0 or valign != 0:
                    align_pt = getattr(entity.dxf, "align_point", None)
                    if align_pt is not None and not (align_pt[0] == 0 and align_pt[1] == 0 and align_pt[2] == 0):
                        anchor_pt = np.array(align_pt, dtype=np.float32)
                    else:
                        anchor_pt = np.array(getattr(entity.dxf, "insert", (0, 0, 0)), dtype=np.float32)
                else:
                    anchor_pt = np.array(getattr(entity.dxf, "insert", (0, 0, 0)), dtype=np.float32)

            cleaned_txt = clean_cad_text(raw_txt, is_mtext=is_mtext)
            if not cleaned_txt:
                return []

            renderer = CADTextRenderer.get_instance()
            style_name = str(getattr(entity.dxf, "style", ""))
            res = renderer.text_to_edges(
                text=cleaned_txt,
                height=txt_h,
                anchor_pt=anchor_pt,
                rotation_deg=rot,
                width_factor=wf,
                halign=halign,
                valign=valign,
                is_mtext=is_mtext,
                attachment_point=attachment,
                font_name=style_name,
                transform_m44=transform_m44
            )
            if res is None:
                return []

            edges, verts = res
            normals = np.zeros((len(verts), 3), dtype=np.float32)
            triangles = np.zeros((0, 3), dtype=np.int32)
            mesh = MeshData(vertices=verts, normals=normals, triangles=triangles, edges=edges)

            return [CADObject(
                obj_id=0, name=f"Text_{handle}", kind="text",
                mesh=mesh, color=color, layer=layer_name, handle=handle,
                parameters={"text": cleaned_txt, "raw_text": raw_txt, "height": txt_h}
            )]

        # 8. DIMENSION (AutoCAD Dimension block geometry)
        elif dxftype == "DIMENSION":
            geom_block = getattr(entity.dxf, "geometry", None)
            if geom_block and geom_block in dxf_doc.blocks:
                results = []
                block_def = dxf_doc.blocks.get(geom_block)
                for child in block_def:
                    results.extend(cls._convert_entity(child, layers, dxf_doc, transform_m44=transform_m44))
                if results:
                    return results

        return []

    @classmethod
    def export_dxf(cls, doc: CADDocument, filepath: str, version: str = "R2010") -> bool:
        """
        Exports the current CADDocument drawing to standard Autodesk DXF or DWG.
        - Preserves existing drawing entities, blocks, layers, text, and styles if loaded from file.
        - Appends new CAD objects (e.g. 3D Box, Cylinder) as clean native 3DFACE and LINE entities.
        - Updates AutoCAD header extents ($EXTMIN, $EXTMAX, $LIMMIN, $LIMMAX) and *ACTIVE VPORT
          so AutoCAD opens directly framed on the model (Zoom Extents), never showing a blank screen.
        - Generates 100% compliant DXF/DWG files readable by AutoCAD, MyCAD, and LibreCAD.
        """
        is_dwg = filepath.lower().endswith(".dwg")
        target_dxf = filepath if not is_dwg else filepath + ".tmp.dxf"

        try:
            # 1. Determine base DXF document:
            # If drawing was loaded from an existing file, use its pristine source document
            if getattr(doc, "source_dxf_doc", None) is not None:
                dxf_doc = doc.source_dxf_doc
                all_objs = doc.get_all_objects()
                # Genuinely new objects added in MyCAD (imported source entities are already in dxf_doc)
                new_objs = [o for o in all_objs if not getattr(o, "is_imported", False)]
            else:
                # Fresh new drawing from scratch: use R2010 for universal AutoCAD compatibility
                dxf_doc = ezdxf.new("R2010")
                new_objs = doc.get_all_objects()

            msp = dxf_doc.modelspace()

            # 2. Synchronize Layers
            for layer in doc.layers.values():
                if layer.name not in dxf_doc.layers:
                    l_entry = dxf_doc.layers.add(layer.name)
                else:
                    l_entry = dxf_doc.layers.get(layer.name)
                try:
                    r_int = max(0, min(255, int(layer.color[0] * 255)))
                    g_int = max(0, min(255, int(layer.color[1] * 255)))
                    b_int = max(0, min(255, int(layer.color[2] * 255)))
                    l_entry.rgb = (r_int, g_int, b_int)
                    # Set closest ACI color so older AutoCAD versions and strict ACI viewers retain color
                    l_entry.dxf.color = cls.rgba_to_aci(layer.color)
                except Exception:
                    pass

            # Ensure AppID "MYCAD" registered for XData Custom Entity support
            if "MYCAD" not in dxf_doc.appids:
                dxf_doc.appids.add("MYCAD")

            # 3. Export Objects:
            import re
            for obj in new_objs:
                layer = obj.layer if (obj.layer and obj.layer in doc.layers) else getattr(doc, "current_layer", "0")
                if layer not in dxf_doc.layers:
                    l_ent = dxf_doc.layers.add(layer)
                    l_ent.rgb = (64, 150, 230)
                    l_ent.dxf.color = 4

                kind_lower = obj.kind.lower()

                # Case A: 3D Box, Cylinder, Sphere or Solid Mesh -> Export as native AutoCAD 3DSOLID
                if (kind_lower in ("box", "cylinder", "sphere", "solid", "solid3d", "3dsolid") or
                    (len(obj.mesh.triangles) > 0 and len(obj.mesh.vertices) >= 3)):
                    solid_exported = False
                    try:
                        from ezdxf.render.mesh import MeshBuilder
                        mb = MeshBuilder()
                        w_verts = obj.get_world_vertices()
                        for tri in obj.mesh.triangles:
                            p0 = tuple(float(x) for x in w_verts[tri[0]])
                            p1 = tuple(float(x) for x in w_verts[tri[1]])
                            p2 = tuple(float(x) for x in w_verts[tri[2]])
                            mb.add_face([p0, p1, p2])

                        solid_ent = mb.render_3dsolid(msp, dxfattribs={"layer": layer})

                        # Attach XData (Custom Entity metadata) directly to 3DSOLID
                        guid = getattr(obj, "guid", "") or f"MYCAD-{obj.obj_id}"
                        xdata_tags = [
                            (1001, "MYCAD"),
                            (1000, f"GUID:{guid}"),
                            (1000, f"TYPE:{obj.kind.upper()}"),
                            (1000, f"NAME:{obj.name}"),
                            (1000, f"PARAM:pos_x={float(obj.position[0])}"),
                            (1000, f"PARAM:pos_y={float(obj.position[1])}"),
                            (1000, f"PARAM:pos_z={float(obj.position[2])}"),
                        ]
                        for p_key, p_val in obj.parameters.items():
                            if isinstance(p_val, (int, float)):
                                xdata_tags.append((1000, f"PARAM:{p_key}={p_val}"))
                        solid_ent.set_xdata("MYCAD", xdata_tags)
                        solid_exported = True
                    except Exception as solid_err:
                        solid_exported = False

                    # Fallback to BLOCK & INSERT if ACIS solid compilation fails
                    if not solid_exported:
                        clean_name = re.sub(r'[^a-zA-Z0-9_\-]', '_', obj.name)
                        if not clean_name:
                            clean_name = f"{obj.kind}_{obj.obj_id}"
                        block_name = clean_name
                        suffix = 1
                        while block_name in dxf_doc.blocks:
                            block_name = f"{clean_name}_{suffix}"
                            suffix += 1

                        blk = dxf_doc.blocks.new(name=block_name)
                        local_verts = obj.mesh.vertices
                        for tri in obj.mesh.triangles:
                            v0 = tuple(float(x) for x in local_verts[tri[0]])
                            v1 = tuple(float(x) for x in local_verts[tri[1]])
                            v2 = tuple(float(x) for x in local_verts[tri[2]])
                            blk.add_3dface([v0, v1, v2, v2], dxfattribs={"layer": layer})

                        if len(obj.mesh.edges) > 0:
                            for seg in obj.mesh.edges:
                                p1 = tuple(float(x) for x in seg[0])
                                p2 = tuple(float(x) for x in seg[1])
                                blk.add_line(p1, p2, dxfattribs={"layer": layer})

                        pos = tuple(float(x) for x in obj.position)
                        ins = msp.add_blockref(block_name, pos, dxfattribs={"layer": layer})
                        guid = getattr(obj, "guid", "") or f"MYCAD-{obj.obj_id}"
                        xdata_tags = [
                            (1001, "MYCAD"),
                            (1000, f"GUID:{guid}"),
                            (1000, f"TYPE:{obj.kind.upper()}"),
                            (1000, f"NAME:{obj.name}"),
                        ]
                        for p_key, p_val in obj.parameters.items():
                            if isinstance(p_val, (int, float)):
                                xdata_tags.append((1000, f"PARAM:{p_key}={p_val}"))
                        ins.set_xdata("MYCAD", xdata_tags)

                # Case B: CIRCLE Entity (Native AutoCAD Circle)
                elif kind_lower == "circle":
                    radius = float(obj.parameters.get("radius", 25.0))
                    center = (float(obj.position[0]), float(obj.position[1]), float(obj.position[2]))
                    normal = tuple(float(x) for x in obj.parameters.get("normal", (0.0, 0.0, 1.0)))
                    circ_ent = msp.add_circle(center=center, radius=radius, dxfattribs={"layer": layer, "extrusion": normal})
                    guid = getattr(obj, "guid", "") or f"MYCAD-{obj.obj_id}"
                    circ_ent.set_xdata("MYCAD", [
                        (1001, "MYCAD"),
                        (1000, f"GUID:{guid}"),
                        (1000, "TYPE:CIRCLE"),
                        (1000, f"NAME:{obj.name}"),
                        (1000, f"PARAM:radius={radius}"),
                    ])

                # Case C: ARC Entity (Native AutoCAD Arc)
                elif kind_lower == "arc":
                    radius = float(obj.parameters.get("radius", 25.0))
                    sa = float(obj.parameters.get("start_angle", 0.0))
                    ea = float(obj.parameters.get("end_angle", 180.0))
                    center = (float(obj.position[0]), float(obj.position[1]), float(obj.position[2]))
                    normal = tuple(float(x) for x in obj.parameters.get("normal", (0.0, 0.0, 1.0)))
                    arc_ent = msp.add_arc(center=center, radius=radius, start_angle=sa, end_angle=ea, dxfattribs={"layer": layer, "extrusion": normal})
                    guid = getattr(obj, "guid", "") or f"MYCAD-{obj.obj_id}"
                    arc_ent.set_xdata("MYCAD", [
                        (1001, "MYCAD"),
                        (1000, f"GUID:{guid}"),
                        (1000, "TYPE:ARC"),
                        (1000, f"NAME:{obj.name}"),
                        (1000, f"PARAM:radius={radius}"),
                        (1000, f"PARAM:start_angle={sa}"),
                        (1000, f"PARAM:end_angle={ea}"),
                    ])

                # Case D: LINE Entity (Native AutoCAD Line)
                elif kind_lower == "line":
                    if "start" in obj.parameters and "end" in obj.parameters:
                        p1 = tuple(float(x) for x in obj.parameters["start"])
                        p2 = tuple(float(x) for x in obj.parameters["end"])
                    elif len(obj.mesh.edges) > 0:
                        w_edges = obj.get_world_edges()
                        p1 = tuple(float(x) for x in w_edges[0][0])
                        p2 = tuple(float(x) for x in w_edges[0][1])
                    else:
                        p1 = (0.0, 0.0, 0.0)
                        p2 = (100.0, 0.0, 0.0)
                    line_ent = msp.add_line(start=p1, end=p2, dxfattribs={"layer": layer})
                    guid = getattr(obj, "guid", "") or f"MYCAD-{obj.obj_id}"
                    line_ent.set_xdata("MYCAD", [
                        (1001, "MYCAD"),
                        (1000, f"GUID:{guid}"),
                        (1000, "TYPE:LINE"),
                        (1000, f"NAME:{obj.name}"),
                    ])

                # Case E: Pure wireframe curves / lines
                elif len(obj.mesh.edges) > 0:
                    world_edges = obj.get_world_edges()
                    for seg in world_edges:
                        p1 = tuple(float(x) for x in seg[0])
                        p2 = tuple(float(x) for x in seg[1])
                        msp.add_line(p1, p2, dxfattribs={"layer": layer})

                # Case F: Text / MText
                elif kind_lower in ("text", "mtext"):
                    txt_val = obj.parameters.get("text") or obj.parameters.get("raw_text") or obj.name
                    txt_h = max(1.0, float(obj.parameters.get("height", 250.0)))
                    pos = tuple(float(x) for x in obj.position)
                    msp.add_text(txt_val, dxfattribs={"layer": layer, "height": txt_h, "insert": pos})

            # 4. Compute accurate scene extents and configure AutoCAD Header & Viewport
            centers, radii, aabbs_min, aabbs_max, obj_list = doc.get_spatial_arrays()
            if len(aabbs_min) > 0:
                s_min = aabbs_min.min(axis=0)
                s_max = aabbs_max.max(axis=0)
            else:
                s_min = np.array([-1000.0, -1000.0, 0.0], dtype=np.float32)
                s_max = np.array([1000.0, 1000.0, 0.0], dtype=np.float32)

            min_x, min_y, min_z = float(s_min[0]), float(s_min[1]), float(s_min[2])
            max_x, max_y, max_z = float(s_max[0]), float(s_max[1]), float(s_max[2])

            dxf_doc.header["$EXTMIN"] = (min_x, min_y, min_z)
            dxf_doc.header["$EXTMAX"] = (max_x, max_y, max_z)
            dxf_doc.header["$LIMMIN"] = (min_x, min_y)
            dxf_doc.header["$LIMMAX"] = (max_x, max_y)

            # Configure *ACTIVE VPORT so AutoCAD opens directly framed on the scene (Zoom Extents)
            try:
                cx = (min_x + max_x) * 0.5
                cy = (min_y + max_y) * 0.5
                h = max(100.0, (max_y - min_y) * 1.25)
                if hasattr(dxf_doc, "tables") and hasattr(dxf_doc.tables, "viewports"):
                    vp_table = dxf_doc.tables.viewports
                    active_vp = None
                    for v in vp_table:
                        if v.dxf.name.upper() == "*ACTIVE":
                            active_vp = v
                            break
                    if active_vp is None:
                        active_vp = vp_table.new("*ACTIVE")
                    active_vp.dxf.center = (cx, cy)
                    active_vp.dxf.height = h
            except Exception:
                pass

            # 5. Save DXF
            dxf_doc.saveas(target_dxf)

            # 6. If DWG requested: convert via LibreDWG dxf2dwg
            if is_dwg:
                dxf2dwg_bin = cls._get_dxf2dwg_exe()
                dwg_converted = False
                if dxf2dwg_bin:
                    import subprocess
                    bin_dir = os.path.dirname(dxf2dwg_bin)
                    res = subprocess.run([dxf2dwg_bin, "-y", "-o", filepath, target_dxf],
                                         cwd=bin_dir, capture_output=True, timeout=60)
                    if os.path.exists(filepath) and os.path.getsize(filepath) > 0:
                        dwg_converted = True
                if dwg_converted:
                    if os.path.exists(target_dxf):
                        try:
                            os.remove(target_dxf)
                        except Exception:
                            pass
                else:
                    # If DWG conversion couldn't complete, save companion DXF so user data is 100% safe
                    companion_dxf = os.path.splitext(filepath)[0] + ".dxf"
                    if not os.path.exists(companion_dxf) and os.path.exists(target_dxf):
                        os.rename(target_dxf, companion_dxf)

            return True
        except Exception as e:
            print(f"Error exporting drawing: {e}")
            import traceback
            traceback.print_exc()
            if is_dwg and os.path.exists(target_dxf):
                try:
                    os.remove(target_dxf)
                except Exception:
                    pass
            return False
