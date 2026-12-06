# -*- coding: utf-8 -*-
"""
Sample CAD Plugin for MyCAD APPLOAD / NETLOAD demonstration
Adds an automated parametric L-Bracket mechanical generator command: 'bracket'
"""

__plugin_name__ = "Mechanical Bracket Generator"
__author__ = "CAD Automation Specialist"
__version__ = "1.2.0"
__description__ = "Generates industrial parametric L-brackets with bolt holes."

import numpy as np


def create_bracket(context, width=30.0, height=30.0, thickness=5.0, depth=20.0):
    """Generates an L-shaped bracket in the CAD scene."""
    from commands.primitive_commands import CreateBoxCommand

    doc = context.doc
    cmd_mgr = context.cmd_mgr

    # Base flange
    cmd_base = CreateBoxCommand(
        doc, width, thickness, depth,
        position=(width / 2.0, thickness / 2.0, 0.0),
        name="Bracket_Base"
    )
    cmd_mgr.execute(cmd_base)

    # Vertical flange
    cmd_vert = CreateBoxCommand(
        doc, thickness, height - thickness, depth,
        position=(thickness / 2.0, thickness + (height - thickness) / 2.0, 0.0),
        name="Bracket_Vertical"
    )
    cmd_mgr.execute(cmd_vert)

    context.log(f"Bracket Generator: Created L-Bracket ({width}x{height}x{depth}, t={thickness})")


def initialize(context):
    """Entry point called by APPLOAD / NETLOAD."""
    context.log("Bracket Plugin initializing...")

    def run_bracket_cmd(*args):
        w = float(args[0]) if len(args) > 0 else 40.0
        h = float(args[1]) if len(args) > 1 else 40.0
        t = float(args[2]) if len(args) > 2 else 6.0
        d = float(args[3]) if len(args) > 3 else 25.0
        create_bracket(context, w, h, t, d)

    # Register CLI command and toolbar button
    context.register_command("bracket", run_bracket_cmd, tooltip="Create Parametric L-Bracket (APPLOAD Plugin)")
    context.log("Command 'bracket [w] [h] [t] [d]' registered successfully!")
