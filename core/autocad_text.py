# -*- coding: utf-8 -*-
r"""
AutoCAD Text & MTEXT Vector Geometry Engine:
Converts AutoCAD 2D/3D TEXT and MTEXT entities into high-performance vector line segments (edges)
and meshes for native, zero-lag rendering in CADViewport.

Supports:
- AutoCAD MTEXT inline format stripping (\P, \A1;, \H..., \W..., font specs)
- AutoCAD Unicode escapes: \\U+XXXX (e.g. \\U+1EE6 -> Ủ, \\U+00B0 -> °)
- AutoCAD Percent codes: %%d (deg), %%p (plus/minus), %%c (diameter), %%u (underline)
- Vietnamese VNI-Windows to Unicode conversion (e.g. PHOØNG KHAÙCH -> PHÒNG KHÁCH)
- Vietnamese TCVN3 / ABC to Unicode conversion (fonts starting with .Vn)
- AutoCAD Horizontal and Vertical alignments (Left, Center, Right, Middle, Top, Baseline)
- AutoCAD MTEXT 9-point Attachment points (TopLeft, MiddleCenter, BottomRight, etc.)
- In-plane 2D rotation & 3D extrusion/OCS transformation
"""

import math
import re
import numpy as np
from typing import Optional, Tuple
from PySide6 import QtGui, QtCore, QtWidgets

from ezdxf.tools.text import plain_mtext, plain_text

# Comprehensive VNI-Windows to Unicode mapping table
VNI_TO_UNICODE = {
    'aù': 'á', 'aø': 'à', 'aû': 'ả', 'aõ': 'ã', 'aï': 'ạ',
    'AÙ': 'Á', 'AØ': 'À', 'AÛ': 'Ả', 'AÕ': 'Ã', 'AÏ': 'Ạ',
    'aê': 'ă', 'aé': 'ắ', 'aè': 'ằ', 'aú': 'ẳ', 'aü': 'ẵ', 'aë': 'ặ',
    'AÊ': 'Ă', 'AÉ': 'Ắ', 'AÈ': 'Ằ', 'AÚ': 'Ẳ', 'AÜ': 'Ẵ', 'AË': 'Ặ',
    'aâ': 'â', 'aá': 'ấ', 'aà': 'ầ', 'aå': 'ẩ', 'aã': 'ẫ', 'aä': 'ậ',
    'AÂ': 'Â', 'AÁ': 'Ấ', 'AÀ': 'Ầ', 'AÅ': 'Ẩ', 'AÃ': 'Ẫ', 'AÄ': 'Ậ',
    'eù': 'é', 'eø': 'è', 'eû': 'ẻ', 'eõ': 'ẽ', 'eï': 'ẹ',
    'EÙ': 'É', 'EØ': 'È', 'EÛ': 'Ẻ', 'EÕ': 'Ẽ', 'EÏ': 'Ẹ',
    'eâ': 'ê', 'eá': 'ế', 'eà': 'ề', 'eå': 'ể', 'eã': 'ễ', 'eä': 'ệ',
    'EÂ': 'Ê', 'EÁ': 'Ế', 'EÀ': 'Ề', 'EÅ': 'Ể', 'EÃ': 'Ễ', 'EÄ': 'Ệ',
    'í': 'í', 'ì': 'ì', 'ỉ': 'ỉ', 'ĩ': 'ĩ', 'ị': 'ị',
    'Í': 'Í', 'Ì': 'Ì', 'Ỉ': 'Ỉ', 'Ĩ': 'Ĩ', 'Ị': 'Ị',
    'où': 'ó', 'oø': 'ò', 'oû': 'ỏ', 'oõ': 'õ', 'oï': 'ọ',
    'OÙ': 'Ó', 'OØ': 'Ò', 'OÛ': 'Ỏ', 'OÕ': 'Õ', 'OÏ': 'Ọ',
    'oâ': 'ô', 'oá': 'ố', 'oà': 'ồ', 'oå': 'ổ', 'oã': 'ỗ', 'oä': 'ộ',
    'OÂ': 'Ô', 'OÁ': 'Ố', 'OÀ': 'Ồ', 'OÅ': 'Ổ', 'OÃ': 'Ỗ', 'OÄ': 'Ộ',
    'ô': 'ơ', 'ôù': 'ớ', 'ôø': 'ờ', 'ôû': 'ở', 'ôõ': 'ỡ', 'ôï': 'ợ',
    'Ô': 'Ơ', 'ÔÙ': 'Ớ', 'ÔØ': 'Ờ', 'ÔÛ': 'Ở', 'ÔÕ': 'Ỡ', 'ÔÏ': 'Ợ',
    'uù': 'ú', 'uø': 'ù', 'uû': 'ủ', 'uõ': 'ũ', 'uï': 'ụ',
    'UÙ': 'Ú', 'UØ': 'Ù', 'UÛ': 'Ủ', 'UÕ': 'Ũ', 'UÏ': 'Ụ',
    'ö': 'ư', 'öù': 'ứ', 'öø': 'ừ', 'öû': 'ử', 'öõ': 'ữ', 'öï': 'ự',
    'Ö': 'Ư', 'ÖÙ': 'Ứ', 'ÖØ': 'Ừ', 'ÖÛ': 'Ử', 'ÖÕ': 'Ữ', 'ÖÏ': 'Ự',
    'yù': 'ý', 'yø': 'ỳ', 'yû': 'ỷ', 'yõ': 'ỹ', 'yï': 'ỵ',
    'YÙ': 'Ý', 'YØ': 'Ỳ', 'YÛ': 'Ỷ', 'YÕ': 'Ỹ', 'YÏ': 'Ỵ',
    'ñ': 'đ', 'Ñ': 'Đ',
    'Ø': 'Ò', 'Ù': 'Ù', 'Ú': 'Ú', 'Û': 'Ủ', 'Õ': 'Õ', 'Ï': 'Ị',
}

# TCVN3 (ABC) to Unicode mapping table
TCVN3_TO_UNICODE = {
    '¸': 'á', 'µ': 'à', '¶': 'ả', '·': 'ã', '¹': 'ạ',
    '¨': 'ă', '¾': 'ắ', '»': 'ằ', '¼': 'ẳ', '½': 'ẵ', 'Æ': 'ặ',
    '©': 'â', 'Ê': 'ấ', 'Ç': 'ầ', 'È': 'ẩ', 'É': 'ẫ', 'Ë': 'ậ',
    'Ð': 'é', 'Ì': 'è', 'Î': 'ẻ', 'Ï': 'ẽ', 'Ñ': 'ẹ',
    'ª': 'ê', 'Õ': 'ế', 'Ò': 'ề', 'Ó': 'ể', 'Ô': 'ễ', 'Ö': 'ệ',
    'Ý': 'í', '×': 'ì', 'Ø': 'ỉ', 'Ü': 'ĩ', 'Þ': 'ị',
    'ã': 'ó', 'ß': 'ò', 'á': 'ỏ', 'â': 'õ', 'ä': 'ọ',
    '«': 'ô', 'è': 'ố', 'å': 'ồ', 'æ': 'ổ', 'ç': 'ỗ', 'é': 'ộ',
    '¬': 'ơ', 'í': 'ớ', 'ê': 'ờ', 'ë': 'ở', 'ì': 'ỡ', 'î': 'ợ',
    'ó': 'ú', 'ï': 'ù', 'ñ': 'ủ', 'ò': 'ũ', 'ô': 'ụ',
    '­': 'ư', 'ø': 'ứ', 'õ': 'ừ', 'ö': 'ử', '÷': 'ữ', 'ù': 'ự',
    'ý': 'ý', 'ú': 'ỳ', 'û': 'ỷ', 'ü': 'ỹ', 'þ': 'ỵ',
    '®': 'đ', '§': 'Đ', '¡': 'Ă', '¢': 'Â', '£': 'Ê', '¤': 'Ô', '¥': 'Ơ', '¦': 'Ư',
}

# Pre-compiled regex for AutoCAD Unicode escape \U+XXXX
RE_ACAD_UNICODE = re.compile(r'\\U\+([0-9a-fA-F]{4})')


def clean_cad_text(raw_text: str, is_mtext: bool = True) -> str:
    r"""
    Decodes and cleans raw AutoCAD TEXT / MTEXT string into human-readable Unicode text.
    Handles MTEXT formatting, \U+XXXX escapes, %% codes, and Vietnamese codepages.
    """
    if not raw_text:
        return ""

    raw_str = str(raw_text)

    # 1. Strip MTEXT formatting tags if applicable
    if is_mtext:
        try:
            text = plain_mtext(raw_str)
        except Exception:
            text = raw_str
    else:
        try:
            text = plain_text(raw_str)
        except Exception:
            text = raw_str

    # 2. Decode AutoCAD Unicode escapes (\U+XXXX)
    text = RE_ACAD_UNICODE.sub(lambda m: chr(int(m.group(1), 16)), text)

    # 3. Decode AutoCAD Percent Codes
    text = text.replace('%%d', '°').replace('%%D', '°')
    text = text.replace('%%p', '±').replace('%%P', '±')
    text = text.replace('%%c', 'Ø').replace('%%C', 'Ø')
    text = text.replace('%%u', '').replace('%%U', '')
    text = text.replace('%%%', '%')

    # 4. Vietnamese legacy font codepage decoding
    lower_raw = raw_str.lower()
    if "vni" in lower_raw or any(k in text for k in ('AÙ', 'OØ', 'EÙ', 'UÙ', 'aù', 'oø', 'eù')):
        for k, v in VNI_TO_UNICODE.items():
            text = text.replace(k, v)
    elif ".vn" in lower_raw or any(k in text for k in ('¸', 'µ', '¶', '·', '¹', '§')):
        for k, v in TCVN3_TO_UNICODE.items():
            text = text.replace(k, v)

    return text.strip()


class CADTextRenderer:
    """Singleton helper caching QFont and rendering text to 3D vector edges."""
    _instance: Optional["CADTextRenderer"] = None

    def __init__(self):
        # Default reference font at 100 pt for crisp, jitter-free geometric contour extraction
        self._ref_font = QtGui.QFont("Arial")
        self._ref_font.setPointSizeF(100.0)
        self._ref_font.setWeight(QtGui.QFont.Weight.Normal)
        self._contour_cache: dict[tuple, tuple] = {}

    def _get_line_contour(self, line: str, font: QtGui.QFont):
        key = (line, font.family(), font.pointSizeF())
        cached = self._contour_cache.get(key)
        if cached is not None:
            return cached
        p = QtGui.QPainterPath()
        p.addText(QtCore.QPointF(0, 0), font, line)
        r = p.boundingRect()
        w = float(r.width())
        h = float(r.height()) if r.height() > 0 else 70.0
        left = float(r.left())
        polys = p.toSubpathPolygons()
        poly_pts = [[(float(pt.x()), float(pt.y())) for pt in poly] for poly in polys if len(poly) >= 2]
        res = (left, w, h, poly_pts)
        if len(self._contour_cache) < 5000:
            self._contour_cache[key] = res
        return res

    @classmethod
    def get_instance(cls) -> "CADTextRenderer":
        if cls._instance is None:
            # Ensure QApplication instance exists
            if QtWidgets.QApplication.instance() is None:
                QtWidgets.QApplication([])
            cls._instance = CADTextRenderer()
        return cls._instance

    def text_to_edges(
        self,
        text: str,
        height: float,
        anchor_pt: np.ndarray,
        rotation_deg: float = 0.0,
        width_factor: float = 1.0,
        halign: int = 0,
        valign: int = 0,
        is_mtext: bool = False,
        attachment_point: int = 1,
        font_name: Optional[str] = None,
        transform_m44=None
    ) -> Optional[Tuple[np.ndarray, np.ndarray]]:
        """
        Converts a CAD text entity into contiguous 3D line segments (edges) and vertices.
        Returns:
            (edges_array, vertices_array) or None if text is empty.
            edges_array shape: (K, 2, 3), float32
            vertices_array shape: (N, 3), float32
        """
        if not text or not text.strip():
            return None

        # Select font
        if font_name and font_name.lower() not in ("standard", "arial", ""):
            font = QtGui.QFont(font_name)
            font.setPointSizeF(100.0)
        else:
            font = self._ref_font

        lines = text.split("\n")
        if not lines:
            return None

        # Extract contours for each line using fast cache
        line_contours = [self._get_line_contour(l, font) for l in lines]
        line_widths = [c[1] for c in line_contours]
        line_heights = [c[2] for c in line_contours]

        ref_h = line_heights[0] if line_heights[0] > 0 else 70.0
        scale = (float(height) / max(ref_h, 1.0))
        wf = max(0.1, float(width_factor))
        line_spacing = float(height) * 1.5

        num_lines = len(lines)
        total_block_h = float(height) + (num_lines - 1) * line_spacing

        # Determine rotation trigonometric factors
        rad = math.radians(rotation_deg)
        cos_r = math.cos(rad)
        sin_r = math.sin(rad)

        ax, ay, az = float(anchor_pt[0]), float(anchor_pt[1]), float(anchor_pt[2])

        edges_list = []
        verts_list = []

        for line_idx, (r_left, r_w, r_h, poly_pts) in enumerate(line_contours):
            lw = r_w * scale * wf

            # Calculate horizontal offset for this line
            if is_mtext:
                # MTEXT attachment points:
                # 1, 4, 7: Left | 2, 5, 8: Center | 3, 6, 9: Right
                if attachment_point in (1, 4, 7):
                    x_shift = 0.0
                elif attachment_point in (2, 5, 8):
                    x_shift = -lw * 0.5
                else:
                    x_shift = -lw

                # MTEXT vertical offset:
                # 1, 2, 3: Top | 4, 5, 6: Middle | 7, 8, 9: Bottom
                if attachment_point in (1, 2, 3):
                    y_base = -float(height)
                elif attachment_point in (4, 5, 6):
                    y_base = (total_block_h * 0.5) - float(height)
                else:
                    y_base = total_block_h - float(height)

                y_shift = y_base - line_idx * line_spacing

            else:
                # TEXT alignment:
                # halign: 0 = Left, 1 = Center, 2 = Right
                if halign == 1:
                    x_shift = -lw * 0.5
                elif halign == 2:
                    x_shift = -lw
                else:
                    x_shift = 0.0

                # valign: 0 = Baseline, 1 = Bottom, 2 = Middle, 3 = Top
                if valign == 3:
                    y_shift = -float(height)
                elif valign == 2:
                    y_shift = -float(height) * 0.5
                elif valign == 1:
                    y_shift = 0.0
                else:
                    y_shift = 0.0  # Baseline alignment

            for poly in poly_pts:
                n = len(poly)
                if n < 2:
                    continue

                pts = []
                for i in range(n):
                    px, py = poly[i]
                    # Convert Qt coordinates to AutoCAD baseline coordinates:
                    lx = (px - r_left) * scale * wf + x_shift
                    ly = (-py) * scale + y_shift

                    # In-plane 2D rotation
                    wx = ax + (lx * cos_r - ly * sin_r)
                    wy = ay + (lx * sin_r + ly * cos_r)
                    wz = az

                    if transform_m44 is not None:
                        t_pt = transform_m44.transform((wx, wy, wz))
                        wx, wy, wz = float(t_pt[0]), float(t_pt[1]), float(t_pt[2])

                    pts.append([wx, wy, wz])

                pts = np.array(pts, dtype=np.float32)
                verts_list.append(pts)

                for i in range(len(pts) - 1):
                    edges_list.append([pts[i], pts[i + 1]])
                if not np.allclose(pts[0], pts[-1], atol=1e-4):
                    edges_list.append([pts[-1], pts[0]])

        if not edges_list:
            return None

        edges_arr = np.array(edges_list, dtype=np.float32)
        all_verts = np.vstack(verts_list)
        return edges_arr, all_verts
