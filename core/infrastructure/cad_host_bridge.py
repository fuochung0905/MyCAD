# -*- coding: utf-8 -*-
"""
MyCAD JSON-RPC Bridge Server
Exposes AutoCAD-compatible MyCAD Host APIs (Document, Transaction, Solids/OCCT, Editor)
over a local TCP newline-delimited JSON protocol for .NET plugins (Cad.Host.MyCAD).
"""

from __future__ import annotations
import json
import socket
import threading
import uuid
from typing import Any, Callable, Dict, List, Optional

from core.domain.document import CADDocument
from core.host_api.cad_database_api import CadDatabaseApi, CadTransaction
from core.host_api.editor_api import CadEditorApi
from core.host_api.solid_api import SolidApiService


class CadHostBridgeServer:
    """Localhost TCP JSON-RPC server bridging Cad.Host.MyCAD (.NET) to MyCAD (Python/OCCT)."""

    DEFAULT_HOST = "127.0.0.1"
    DEFAULT_PORT = 18450

    def __init__(
        self,
        doc: Optional[CADDocument] = None,
        log_fn: Optional[Callable[[str], None]] = None,
        host: str = DEFAULT_HOST,
        port: int = DEFAULT_PORT,
    ) -> None:
        self.solids = SolidApiService()
        self.db = CadDatabaseApi(doc=doc, solids=self.solids)
        self.editor = CadEditorApi(self.db.doc, log_fn=log_fn)
        self.host = host
        self.port = port
        self._transactions: Dict[str, CadTransaction] = {}
        self._block_buffers: Dict[str, List[Any]] = {}
        self._server_sock: Optional[socket.socket] = None
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.RLock()

    @property
    def bound_port(self) -> int:
        if self._server_sock is not None:
            return int(self._server_sock.getsockname()[1])
        return self.port

    def start(self) -> int:
        if self._running:
            return self.bound_port
        self._server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server_sock.bind((self.host, self.port))
        self._server_sock.listen(8)
        self._server_sock.settimeout(0.5)
        self._running = True
        self._thread = threading.Thread(target=self._accept_loop, daemon=True, name="MyCAD-HostBridge")
        self._thread.start()
        return self.bound_port

    def stop(self) -> None:
        self._running = False
        if self._server_sock is not None:
            try:
                self._server_sock.close()
            except OSError:
                pass
            self._server_sock = None
        if self._thread is not None:
            self._thread.join(timeout=2.0)
            self._thread = None

    def _accept_loop(self) -> None:
        while self._running and self._server_sock is not None:
            try:
                client, _ = self._server_sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            t = threading.Thread(target=self._handle_client, args=(client,), daemon=True)
            t.start()

    def _handle_client(self, client: socket.socket) -> None:
        with client:
            buf = b""
            while self._running:
                try:
                    chunk = client.recv(65536)
                except OSError:
                    break
                if not chunk:
                    break
                buf += chunk
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    line_str = line.decode("utf-8", errors="replace").strip()
                    if not line_str:
                        continue
                    resp = self.handle_json_line(line_str)
                    try:
                        client.sendall((resp + "\n").encode("utf-8"))
                    except OSError:
                        return

    def handle_json_line(self, line: str) -> str:
        req_id: Any = None
        try:
            req = json.loads(line)
            req_id = req.get("id")
            method = req.get("method", "")
            params = req.get("params") or {}
            with self._lock:
                result = self.dispatch(method, params)
            return json.dumps({"id": req_id, "result": result})
        except Exception as ex:
            return json.dumps({"id": req_id, "error": f"{type(ex).__name__}: {ex}"})

    def dispatch(self, method: str, p: Dict[str, Any]) -> Any:
        # ---- Host ----
        if method == "host.info":
            return {
                "ProductName": "MyCAD Studio",
                "DocumentName": self.db.file_path or "Drawing1.dwg",
                "FilePath": self.db.file_path,
                "InsertionUnits": 4,
            }
        if method == "host.notifyModelChanged":
            self.db.doc.notify_doc_changed()
            return True

        # ---- Transaction ----
        if method == "tx.begin":
            tx_id = uuid.uuid4().hex
            self._transactions[tx_id] = self.db.start_transaction(read_only=bool(p.get("readOnly", False)))
            return tx_id
        if method == "tx.commit":
            tx = self._transactions.get(p["txId"])
            if tx:
                tx.commit()
            return True
        if method == "tx.dispose":
            tx = self._transactions.pop(p["txId"], None)
            if tx:
                tx.dispose()
            return True

        # ---- Block builder buffer ----
        target_list = None
        if p.get("blockBufferId"):
            target_list = self._block_buffers.get(p["blockBufferId"])

        # ---- Entity Writer ----
        if method == "tx.addLine":
            return self.db.add_line(p["start"], p["end"], p.get("style"), target_list)
        if method == "tx.addCircle":
            return self.db.add_circle(p["center"], p["radius"], p.get("normal"), p.get("style"), target_list)
        if method == "tx.addArc":
            return self.db.add_arc(p["center"], p["radius"], p["startAngle"], p["endAngle"], p.get("normal"), p.get("style"), target_list)
        if method == "tx.addPolyline":
            return self.db.add_polyline(p["vertices"], p["closed"], p.get("elevation", 0.0), p.get("normal"), p.get("style"), target_list)
        if method == "tx.addPolyline3d":
            return self.db.add_polyline3d(p["points"], p["closed"], p.get("style"), target_list)
        if method == "tx.addText":
            return self.db.add_text(p["position"], p["text"], p["height"], p.get("rotation", 0.0), p.get("justify", "Left"), p.get("style"), target_list)
        if method == "tx.addMText":
            return self.db.add_mtext(p["location"], p["contents"], p["height"], p.get("width", 0.0), p.get("normal"), p.get("style"), target_list)
        if method == "tx.addSolid":
            return self.db.add_solid(p["solidId"], p.get("style"), target_list)
        if method == "tx.addBlockReference":
            return self.db.add_block_reference(p["blockName"], p["transform"], p.get("style"), target_list)
        if method == "tx.addDimension":
            return self.db.add_dimension(p["dimKind"], p.get("params", {}), p.get("style"), target_list)
        if method == "tx.addTable":
            return self.db.add_table(p["table"], p.get("style"), target_list)

        # ---- Read / Modify ----
        if method == "tx.modelSpaceEntities":
            return self.db.model_space_entities()
        if method == "tx.exists":
            return self.db.exists(int(p["id"]))
        if method == "tx.getBounds":
            return self.db.get_bounds(int(p["id"]))
        if method == "tx.getInfo":
            return self.db.get_info(int(p["id"]))
        if method == "tx.getHandle":
            return self.db.get_handle(int(p["id"]))
        if method == "tx.findByHandle":
            return self.db.find_by_handle(int(p["handle"]))
        if method == "tx.explode":
            return self.db.explode(int(p["id"]))
        if method == "tx.transform":
            self.db.transform_entity(int(p["id"]), p["transform"])
            return True
        if method == "tx.erase":
            self.db.erase_entity(int(p["id"]))
            return True
        if method == "tx.setStyle":
            self.db.set_style(int(p["id"]), p["style"])
            return True
        if method == "tx.deepClone":
            res = self.db.deep_clone([int(x) for x in p["ids"]])
            return {str(k): v for k, v in res.items()}
        if method == "tx.groupIntoBlock":
            return self.db.group_into_block([int(x) for x in p["ids"]], p["blockName"], p["basePoint"])

        # ---- Blocks & Layers ----
        if method == "tx.hasBlock":
            return self.db.has_block(p["name"])
        if method == "tx.defineBlockBegin":
            bid = uuid.uuid4().hex
            self._block_buffers[bid] = []
            return bid
        if method == "tx.defineBlockCommit":
            bid = p["blockBufferId"]
            ents = self._block_buffers.pop(bid, [])
            self.db.define_block(p["name"], lambda lst: lst.extend(ents), p.get("description", ""))
            return True
        if method == "tx.blockContents":
            return self.db.block_contents(p["name"])
        if method == "tx.ensureLayer":
            self.db.ensure_layer(
                p["name"],
                p.get("colorIndex", 7),
                p.get("linetype"),
                p.get("lineweight"),
                p.get("plottable", True),
                p.get("description", ""),
            )
            return True
        if method == "tx.getLayers":
            return self.db.get_layers()

        # ---- Metadata ----
        if method == "tx.readEntityData":
            return self.db.read_entity_data(int(p["id"]), p["key"])
        if method == "tx.writeEntityData":
            self.db.write_entity_data(int(p["id"]), p["key"], p["value"])
            return True
        if method == "tx.removeEntityData":
            self.db.remove_entity_data(int(p["id"]), p["key"])
            return True
        if method == "tx.getEntityDataKeys":
            return self.db.get_entity_data_keys(int(p["id"]))
        if method == "tx.readEntityTag":
            return self.db.read_entity_tag(int(p["id"]), p["appName"])
        if method == "tx.writeEntityTag":
            self.db.write_entity_tag(int(p["id"]), p["appName"], p["value"])
            return True
        if method == "tx.readDocumentData":
            return self.db.read_document_data(p["key"])
        if method == "tx.writeDocumentData":
            self.db.write_document_data(p["key"], p["value"])
            return True

        # ---- Solids in drawing & DXF ----
        if method == "tx.openSolid":
            return self.db.open_solid(int(p["id"]))
        if method == "tx.collectSolidCopies":
            return self.db.collect_solid_copies(int(p["id"]))
        if method == "tx.exportDxf":
            self.db.export_dxf(p)
            return True

        # ---- Solid Factory & Solid3d ----
        if method == "solids.createBox":
            return self.solids.create_box(p["lengthX"], p["widthY"], p["heightZ"])
        if method == "solids.createFrustum":
            return self.solids.create_frustum(p["height"], p["bottomRadius"], p["topRadius"])
        if method == "solids.createCylinder":
            return self.solids.create_cylinder(p["radius"], p["height"])
        if method == "solids.createSphere":
            return self.solids.create_sphere(p["radius"])
        if method == "solids.createExtruded":
            return self.solids.create_extruded(p["loops"], p["height"], p.get("taperAngle", 0.0))
        if method == "solids.createRevolved":
            return self.solids.create_revolved(p["loops"], p["axisPoint"], p["axisDirection"], p["angle"])
        if method == "solids.createFromMesh":
            return self.solids.create_from_mesh(p["vertices"], p["faces"], p.get("smooth", False))
        if method == "solids.dispose":
            self.solids.dispose_solid(p["solidId"])
            return True
        if method == "solids.getProps":
            return self.solids.get_properties(p["solidId"])
        if method == "solids.transform":
            self.solids.transform(p["solidId"], p["transform"])
            return True
        if method == "solids.unite":
            self.solids.unite(p["solidId"], p["toolId"])
            return True
        if method == "solids.subtract":
            self.solids.subtract(p["solidId"], p["toolId"])
            return True
        if method == "solids.intersect":
            self.solids.intersect(p["solidId"], p["toolId"])
            return True
        if method == "solids.clone":
            return self.solids.clone(p["solidId"])
        if method == "solids.slice":
            return self.solids.slice_solid(p["solidId"], p["origin"], p["normal"], p.get("returnOtherHalf", False))
        if method == "solids.section":
            return self.solids.section_solid(p["solidId"], p["origin"], p["normal"])
        if method == "solids.checkInterference":
            return self.solids.check_interference(p["solidId"], p["otherId"], p.get("createCommonSolid", False))

        # ---- Editor ----
        if method == "editor.writeMessage":
            self.editor.write_message(p["message"])
            return True
        if method == "editor.getImpliedSelection":
            return self.editor.get_implied_selection()
        if method == "editor.setImpliedSelection":
            self.editor.set_implied_selection([int(x) for x in p["ids"]])
            return True
        if method == "editor.getPoint":
            return self.editor.get_point(p["message"], p.get("basePoint"), p.get("allowNone", False), p.get("keywords"))
        if method == "editor.getEntity":
            return self.editor.get_entity(p["message"], p.get("allowedKinds"), p.get("allowNone", False))
        if method == "editor.getSelection":
            return self.editor.get_selection(p["message"], p.get("allowedKinds"))
        if method == "editor.getKeyword":
            return self.editor.get_keyword(p["message"], p["keywords"], p.get("defaultKeyword"), p.get("allowNone", True))
        if method == "editor.getDouble":
            return self.editor.get_double(p["message"], p["defaultValue"], p.get("allowNone", True))
        if method == "editor.getInteger":
            return self.editor.get_integer(p["message"], p["defaultValue"], p.get("allowNone", True))
        if method == "editor.getString":
            return self.editor.get_string(p["message"], p.get("defaultValue", ""))
        if method == "editor.getUcs":
            return self.editor.current_ucs
        if method == "editor.setUcs":
            self.editor.set_ucs(p["matrix"])
            return True

        raise ValueError(f"Unknown bridge method: {method}")
