# -*- coding: utf-8 -*-
"""
Comprehensive test suite for MyCAD AutoCAD-compatible Host APIs & JSON-RPC Bridge:
- ACI color conversions
- CadDatabaseApi (Layers, Handles, Transactions Commit/Rollback, Entities, Blocks, Metadata, DXF Export)
- SolidApiService (OCCT Box/Cylinder/Frustum/Sphere/Extrude/Revolve, Booleans, Slice, Section, Interference)
- CadEditorApi (Prompts, Implied Selection, UCS)
- CadHostBridgeServer (TCP JSON-RPC round-trip)
"""

import json
import math
import os
import socket
import sys
from pathlib import Path

MYCAD_ROOT = str(Path(__file__).resolve().parent.parent)
if MYCAD_ROOT not in sys.path:
    sys.path.insert(0, MYCAD_ROOT)

from core.host_api.aci_colors import aci_to_rgba, rgba_to_aci
from core.host_api.cad_database_api import CadDatabaseApi
from core.host_api.editor_api import CadEditorApi
from core.host_api.solid_api import SolidApiService
from core.infrastructure.cad_host_bridge import CadHostBridgeServer


# =========================================================================
# 1. ACI Colors
# =========================================================================

def test_aci_color_roundtrip():
    red = aci_to_rgba(1)
    assert red == (1.0, 0.0, 0.0, 1.0)
    assert rgba_to_aci(red) == 1

    cyan = aci_to_rgba(4)
    assert cyan == (0.0, 1.0, 1.0, 1.0)
    assert rgba_to_aci(cyan) == 4

    # Extended ACI 10..249 & grayscale 250..255
    r10 = aci_to_rgba(10)
    assert 0.0 <= r10[0] <= 1.0 and r10[3] == 1.0
    g252 = aci_to_rgba(252)
    assert abs(g252[0] - g252[1]) < 1e-6


# =========================================================================
# 2. Database, Layers, Handles & Transaction Commit/Rollback
# =========================================================================

def test_transaction_commit_and_rollback():
    db = CadDatabaseApi()

    # Committed transaction
    with db.start_transaction() as tx:
        db.ensure_layer("CUT_OUTER", 1)
        line_id = db.add_line([0, 0, 0], [100, 0, 0], {"Layer": "CUT_OUTER", "ColorIndex": 1})
        db.write_entity_data(line_id, "PART_ID", "P-001")
        db.write_entity_tag(line_id, "MASTERCAD", "FRAME")
        db.write_document_data("PROJECT_NAME", "Conveyor_A")
        tx.commit()

    assert db.exists(line_id)
    handle = db.get_handle(line_id)
    assert handle > 0
    assert db.find_by_handle(handle) == line_id
    assert db.read_entity_data(line_id, "PART_ID") == "P-001"
    assert db.read_entity_tag(line_id, "MASTERCAD") == "FRAME"
    assert db.read_document_data("PROJECT_NAME") == "Conveyor_A"

    # Uncommitted transaction must roll back on dispose
    with db.start_transaction() as tx2:
        temp_id = db.add_circle([10, 10, 0], 5.0)
        db.write_entity_data(line_id, "PART_ID", "SHOULD_REVERT")
        db.write_document_data("PROJECT_NAME", "SHOULD_REVERT")
        # no tx2.commit()

    assert not db.exists(temp_id)
    assert db.read_entity_data(line_id, "PART_ID") == "P-001"
    assert db.read_document_data("PROJECT_NAME") == "Conveyor_A"


def test_entities_and_get_info():
    db = CadDatabaseApi()
    with db.start_transaction() as tx:
        lid = db.add_line([0, 0, 0], [30, 40, 0])
        cid = db.add_circle([10, 20, 0], 15.0)
        aid = db.add_arc([0, 0, 0], 10.0, 0.0, math.pi / 2.0)
        pid = db.add_polyline(
            [{"X": 0, "Y": 0, "Bulge": 0}, {"X": 100, "Y": 0, "Bulge": 0}, {"X": 100, "Y": 50, "Bulge": 0}],
            closed=True,
        )
        tid = db.add_text([5, 5, 0], "PLATE_1", 3.5)
        tbl_id = db.add_table({"Position": [0, 0, 0], "Title": "BOM", "Headers": ["Item", "Qty"], "Rows": [["A", "2"]]})
        tx.commit()

    l_info = db.get_info(lid)
    assert l_info["Kind"] == "Line"
    assert math.isclose(l_info["Length"], 50.0, rel_tol=1e-5)

    c_info = db.get_info(cid)
    assert c_info["Kind"] == "Circle"
    assert math.isclose(c_info["Radius"], 15.0)
    assert math.isclose(c_info["Length"], 2 * math.pi * 15.0, rel_tol=1e-5)

    a_info = db.get_info(aid)
    assert a_info["Kind"] == "Arc"
    assert math.isclose(a_info["Length"], 10.0 * (math.pi / 2.0), rel_tol=1e-5)

    p_info = db.get_info(pid)
    assert p_info["Kind"] == "Polyline"
    assert p_info["IsClosed"] is True
    assert len(p_info["Vertices"]) == 3

    t_info = db.get_info(tid)
    assert t_info["Kind"] == "Text"
    assert t_info["Text"] == "PLATE_1"

    tbl_info = db.get_info(tbl_id)
    assert tbl_info["Kind"] == "Table"
    assert tbl_info["TableTitle"] == "BOM"


def test_blocks_deep_clone_explode_and_dxf_export(tmp_path):
    db = CadDatabaseApi()
    with db.start_transaction() as tx:
        l1 = db.add_line([0, 0, 0], [100, 0, 0])
        l2 = db.add_line([100, 0, 0], [100, 50, 0])
        db.write_entity_data(l1, "KEY", "VAL")

        clones = db.deep_clone([l1])
        c1 = clones[l1]
        assert c1 != l1
        assert db.read_entity_data(c1, "KEY") == "VAL"

        blk_ref = db.group_into_block([l1, l2], "MY_FRAME", [0, 0, 0])
        assert db.has_block("MY_FRAME")
        assert not db.exists(l1)
        assert db.exists(blk_ref)

        exploded = db.explode(blk_ref)
        assert len(exploded) == 2

        dxf_path = str(tmp_path / "part_export.dxf")
        db.export_dxf({
            "FilePath": dxf_path,
            "LayerOfEntity": {str(c1): "CUT_OUTER"},
            "TargetLayers": {"CUT_OUTER": 1},
            "Transform": [1, 0, 0, 10, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
        })
        tx.commit()

    assert os.path.exists(dxf_path)
    content = Path(dxf_path).read_text(encoding="utf-8")
    assert "CUT_OUTER" in content
    assert "LINE" in content
    assert "110.000000" in content  # 100 + 10 X-translation


# =========================================================================
# 3. OCCT 3D Solid API (ISolidFactory & ICadSolid)
# =========================================================================

def test_occt_solids_factory_and_booleans():
    solids = SolidApiService()

    box_id = solids.create_box(100.0, 50.0, 10.0)
    props = solids.get_properties(box_id)
    assert props["IsEmpty"] is False
    assert math.isclose(props["Volume"], 50000.0, rel_tol=1e-4)
    assert math.isclose(props["Centroid"][0], 0.0, abs_tol=1e-4)

    # Subtract a through-hole cylinder (r=10, h=20)
    hole_id = solids.create_cylinder(10.0, 20.0)
    solids.subtract(box_id, hole_id)
    assert solids.get_properties(hole_id)["IsEmpty"] is True  # AutoCAD empties tool

    expected_vol = 50000.0 - math.pi * 100.0 * 10.0
    assert math.isclose(solids.get_properties(box_id)["Volume"], expected_vol, rel_tol=1e-3)

    # Frustum & Sphere
    fr_id = solids.create_frustum(30.0, 10.0, 5.0)
    assert solids.get_properties(fr_id)["Volume"] > 0.0
    sp_id = solids.create_sphere(10.0)
    assert math.isclose(solids.get_properties(sp_id)["Volume"], (4.0 / 3.0) * math.pi * 1000.0, rel_tol=1e-3)


def test_occt_extrude_with_hole_slice_section_and_interference():
    solids = SolidApiService()

    outer = {
        "PlaneOrigin": [0, 0, 0],
        "PlaneXAxis": [1, 0, 0],
        "PlaneNormal": [0, 0, 1],
        "IsCircle": False,
        "Vertices": [
            {"X": 0, "Y": 0, "Bulge": 0},
            {"X": 40, "Y": 0, "Bulge": 0},
            {"X": 40, "Y": 20, "Bulge": 0},
            {"X": 0, "Y": 20, "Bulge": 0},
        ],
    }
    hole = {
        "PlaneOrigin": [20, 10, 0],
        "PlaneXAxis": [1, 0, 0],
        "PlaneNormal": [0, 0, 1],
        "IsCircle": True,
        "CircleCenter": [0, 0],
        "CircleRadius": 5.0,
    }
    plate_id = solids.create_extruded([outer, hole], 5.0)
    expected_vol = (40.0 * 20.0 - math.pi * 25.0) * 5.0
    assert math.isclose(solids.get_properties(plate_id)["Volume"], expected_vol, rel_tol=1e-3)

    # Section at Z = 2.5
    sec = solids.section_solid(plate_id, [0, 0, 2.5], [0, 0, 1])
    assert math.isclose(sec["Area"], 40.0 * 20.0 - math.pi * 25.0, rel_tol=1e-3)
    assert len(sec["Edges"]) >= 4

    # Slice box at X = 0
    b1 = solids.create_box(20.0, 10.0, 10.0)
    other_half = solids.slice_solid(b1, [0, 0, 0], [1, 0, 0], return_other_half=True)
    assert other_half is not None
    assert math.isclose(solids.get_properties(b1)["Volume"], 1000.0, rel_tol=1e-3)
    assert math.isclose(solids.get_properties(other_half)["Volume"], 1000.0, rel_tol=1e-3)

    # Interference check
    b2 = solids.create_box(20.0, 10.0, 10.0)
    b3 = solids.create_box(20.0, 10.0, 10.0)
    solids.transform(b3, [1, 0, 0, 10, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])
    res = solids.check_interference(b2, b3, create_common_solid=True)
    assert res["Interferes"] is True
    assert res["CommonSolidId"] is not None
    assert math.isclose(solids.get_properties(res["CommonSolidId"])["Volume"], 1000.0, rel_tol=1e-3)


def test_solid_in_drawing_open_and_collect():
    db = CadDatabaseApi()
    with db.start_transaction() as tx:
        s = db.solids.create_box(10, 10, 10)
        eid = db.add_solid(s)
        opened = db.open_solid(eid)
        assert math.isclose(db.solids.get_properties(opened)["Volume"], 1000.0, rel_tol=1e-3)
        copies = db.collect_solid_copies(eid)
        assert len(copies) == 1
        assert math.isclose(db.solids.get_properties(copies[0])["Volume"], 1000.0, rel_tol=1e-3)
        tx.commit()


# =========================================================================
# 4. Editor API
# =========================================================================

def test_editor_prompts_and_selection():
    db = CadDatabaseApi()
    ed = CadEditorApi(db.doc)
    ed.write_message("Hello MyCAD")
    assert "Hello MyCAD" in ed.get_messages()

    ed.push_scripted_input([10.0, 20.0, 30.0])
    pt = ed.get_point("Pick point")
    assert pt["Status"] == "OK" and pt["Point"] == [10.0, 20.0, 30.0]

    ed.push_scripted_input("Yes")
    kw = ed.get_keyword("Confirm?", ["Yes", "No"])
    assert kw["Status"] == "OK" and kw["Keyword"] == "Yes"

    ed.push_scripted_input(42.5)
    dbl = ed.get_double("Thickness", 1.0)
    assert dbl["Status"] == "OK" and dbl["Value"] == 42.5

    lid = db.add_line([0, 0, 0], [10, 0, 0])
    ed.set_implied_selection([lid])
    assert ed.get_implied_selection() == [lid]
    sel = ed.get_selection("Select")
    assert sel["Status"] == "OK" and sel["Ids"] == [lid]


# =========================================================================
# 5. Live TCP JSON-RPC Bridge
# =========================================================================

def test_tcp_json_rpc_bridge():
    server = CadHostBridgeServer(port=0)
    port = server.start()
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=5.0) as sock:
            def rpc(method, params=None):
                req = json.dumps({"id": 1, "method": method, "params": params or {}}) + "\n"
                sock.sendall(req.encode("utf-8"))
                buf = b""
                while not buf.endswith(b"\n"):
                    buf += sock.recv(4096)
                resp = json.loads(buf.decode("utf-8"))
                assert "error" not in resp, resp.get("error")
                return resp["result"]

            info = rpc("host.info")
            assert info["ProductName"] == "MyCAD Studio"
            assert info["InsertionUnits"] == 4

            tx_id = rpc("tx.begin", {"readOnly": False})
            box_id = rpc("solids.createBox", {"lengthX": 20, "widthY": 10, "heightZ": 5})
            eid = rpc("tx.addSolid", {"solidId": box_id})
            rpc("tx.commit", {"txId": tx_id})
            rpc("tx.dispose", {"txId": tx_id})

            assert rpc("tx.exists", {"id": eid}) is True
            ent_info = rpc("tx.getInfo", {"id": eid})
            assert ent_info["Kind"] == "Solid3d"
    finally:
        server.stop()


if __name__ == "__main__":
    import tempfile

    test_aci_color_roundtrip()
    print("[PASS] test_aci_color_roundtrip")
    test_transaction_commit_and_rollback()
    print("[PASS] test_transaction_commit_and_rollback")
    test_entities_and_get_info()
    print("[PASS] test_entities_and_get_info")
    with tempfile.TemporaryDirectory() as td:
        test_blocks_deep_clone_explode_and_dxf_export(Path(td))
    print("[PASS] test_blocks_deep_clone_explode_and_dxf_export")
    test_occt_solids_factory_and_booleans()
    print("[PASS] test_occt_solids_factory_and_booleans")
    test_occt_extrude_with_hole_slice_section_and_interference()
    print("[PASS] test_occt_extrude_with_hole_slice_section_and_interference")
    test_solid_in_drawing_open_and_collect()
    print("[PASS] test_solid_in_drawing_open_and_collect")
    test_editor_prompts_and_selection()
    print("[PASS] test_editor_prompts_and_selection")
    test_tcp_json_rpc_bridge()
    print("[PASS] test_tcp_json_rpc_bridge")
    print("ALL 9 MYCAD HOST API TESTS PASSED!")
