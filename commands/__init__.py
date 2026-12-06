# -*- coding: utf-8 -*-
"""
MyCAD Command Layer Package
Exports all CAD Commands for 2D drafting, 3D solids, surfaces, modifications, and exchange.
"""

from .base_command import CADCommand
from .command_manager import CommandManager

# Primitive 3D & 2D Drafting Commands
from .primitive_commands import (
    CreateBoxCommand, CreateCylinderCommand, CreateSphereCommand,
    CreateConeCommand, CreatePyramidCommand, CreateWedgeCommand, CreateTorusCommand,
    CreateLineCommand, CreatePolylineCommand, CreateCircleCommand, CreateArcCommand,
    CreateRectangleCommand, CreatePolygonCommand, CreateEllipseCommand, CreatePointCommand,
    DeleteObjectCommand
)

# Modification & Editing Commands
from .modify_commands import (
    TranslateCommand, ChangeColorCommand, RotateCommand, ScaleCommand,
    Rotate3DCommand, Scale3DCommand, Mirror3DCommand,
    OffsetCommand, ExplodeCommand, JoinCommand, TrimCommand, ExtendCommand, BreakCommand,
    ArrayRectCommand, ArrayPolarCommand
)

# 3D Solids, Operations, Booleans & Surfaces
from .solid_commands import (
    UnionCommand, SubtractCommand, IntersectCommand,
    ExtrudeCommand, RevolveCommand, FilletEdgeCommand, ChamferEdgeCommand,
    PresspullCommand, SweepCommand, LoftCommand, SectionCommand,
    CopyObjectCommand, MirrorCommand, SliceCommand, ShellCommand,
    CreatePlaneSurfaceCommand, CreateExtrudedSurfaceCommand, CreateRevolvedSurfaceCommand,
    CreateSweptSurfaceCommand, CreateLoftedSurfaceCommand,
    ConvertToSolidCommand, ConvertToSurfaceCommand, ThickenSurfaceCommand
)

# B-Rep & OpenUSD Exchange
from .brep_exchange_commands import ExportBrepCommand, ImportBrepCommand

# All AutoCAD Entity Creation Commands
from .entity_commands import (
    CreateRayCommand, CreateXlineCommand, CreateSplineCommand, CreateHelixCommand, CreateMlineCommand,
    Create3dPolylineCommand, CreateFaceCommand, CreateSubDMeshCommand,
    CreateHatchCommand, CreateRegionCommand, CreateSolid2dCommand, CreateTraceCommand, CreateWipeoutCommand,
    CreateTextCommand, CreateMTextCommand, CreateDimensionCommand,
    CreateLeaderCommand, CreateMLeaderCommand, CreateToleranceCommand,
    CreateBlockCommand, InsertBlockCommand, CreateMInsertBlockCommand, CreateAttributeDefCommand,
    CreateViewportCommand, CreateCameraCommand, AttachImageCommand, AttachUnderlayCommand,
    CreateTableCommand, CreateLightCommand
)

__all__ = [
    "CADCommand", "CommandManager",
    # Primitives
    "CreateBoxCommand", "CreateCylinderCommand", "CreateSphereCommand",
    "CreateConeCommand", "CreatePyramidCommand", "CreateWedgeCommand", "CreateTorusCommand",
    "CreateLineCommand", "CreatePolylineCommand", "CreateCircleCommand", "CreateArcCommand",
    "CreateRectangleCommand", "CreatePolygonCommand", "CreateEllipseCommand", "CreatePointCommand",
    "DeleteObjectCommand",
    # Modify
    "TranslateCommand", "ChangeColorCommand", "RotateCommand", "ScaleCommand",
    "Rotate3DCommand", "Scale3DCommand", "Mirror3DCommand",
    "OffsetCommand", "ExplodeCommand", "JoinCommand", "TrimCommand", "ExtendCommand", "BreakCommand",
    "ArrayRectCommand", "ArrayPolarCommand",
    # 3D Solid & Surface
    "UnionCommand", "SubtractCommand", "IntersectCommand",
    "ExtrudeCommand", "RevolveCommand", "FilletEdgeCommand", "ChamferEdgeCommand",
    "PresspullCommand", "SweepCommand", "LoftCommand", "SectionCommand",
    "CopyObjectCommand", "MirrorCommand", "SliceCommand", "ShellCommand",
    "CreatePlaneSurfaceCommand", "CreateExtrudedSurfaceCommand", "CreateRevolvedSurfaceCommand",
    "CreateSweptSurfaceCommand", "CreateLoftedSurfaceCommand",
    "ConvertToSolidCommand", "ConvertToSurfaceCommand", "ThickenSurfaceCommand",
    # B-Rep Exchange
    "ExportBrepCommand", "ImportBrepCommand",
    # Entities
    "CreateRayCommand", "CreateXlineCommand", "CreateSplineCommand", "CreateHelixCommand", "CreateMlineCommand",
    "Create3dPolylineCommand", "CreateFaceCommand", "CreateSubDMeshCommand",
    "CreateHatchCommand", "CreateRegionCommand", "CreateSolid2dCommand", "CreateTraceCommand", "CreateWipeoutCommand",
    "CreateTextCommand", "CreateMTextCommand", "CreateDimensionCommand",
    "CreateLeaderCommand", "CreateMLeaderCommand", "CreateToleranceCommand",
    "CreateBlockCommand", "InsertBlockCommand", "CreateMInsertBlockCommand", "CreateAttributeDefCommand",
    "CreateViewportCommand", "CreateCameraCommand", "AttachImageCommand", "AttachUnderlayCommand",
    "CreateTableCommand", "CreateLightCommand"
]
