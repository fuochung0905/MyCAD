# -*- coding: utf-8 -*-
"""
MyCAD Host API Package
Provides AutoCAD-compatible Document, Transaction, Solid3d (OCCT), Editor,
and JSON-RPC Bridge APIs so .NET plugins (Cad.Host.MyCAD) can run on MyCAD.
"""

from .aci_colors import aci_to_rgba, rgba_to_aci
from .solid_api import SolidApiService
from .cad_database_api import CadDatabaseApi, CadTransaction
from .editor_api import CadEditorApi

__all__ = [
    "aci_to_rgba",
    "rgba_to_aci",
    "SolidApiService",
    "CadDatabaseApi",
    "CadTransaction",
    "CadEditorApi",
]
