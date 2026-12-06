# -*- coding: utf-8 -*-
"""
MyCAD Plugin: MasterCAD Host Bridge
Starts the local TCP JSON-RPC server so Plugin-Sheet-Metal-CAD (Cad.Host.MyCAD)
can connect to the running MyCAD instance and execute commands.
"""

__plugin_name__ = "MasterCAD Host Bridge"
__author__ = "MasterCAD Team"
__version__ = "1.0.0"
__description__ = "AutoCAD-compatible Host API Bridge for Plugin-Sheet-Metal-CAD."

from core.infrastructure.cad_host_bridge import CadHostBridgeServer

_bridge_server = None


def initialize(context):
    """Entry point called by MyCAD PluginManager (APPLOAD)."""
    global _bridge_server
    if _bridge_server is None:
        _bridge_server = CadHostBridgeServer(
            doc=context.doc,
            log_fn=lambda msg: context.log(msg.strip()),
        )
        port = _bridge_server.start()
        context.log(f"[MasterCAD Bridge] Listening on 127.0.0.1:{port}")

    def bridge_status(*args):
        if _bridge_server is not None:
            context.log(f"[MasterCAD Bridge] Active on 127.0.0.1:{_bridge_server.bound_port}")
        else:
            context.log("[MasterCAD Bridge] Not running.", error=True)

    context.register_command("MASTERCAD_BRIDGE", bridge_status, tooltip="Show MasterCAD Host Bridge status")
