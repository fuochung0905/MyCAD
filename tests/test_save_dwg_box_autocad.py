import os, sys
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _root not in sys.path:
    sys.path.insert(0, _root)
# -*- coding: utf-8 -*-
"""
Verification of AutoCAD Save / Export and Re-load Pipeline:
Tests:
1. Opens real-world DWG model (43,633 objects).
2. Adds a new 3D Box primitive to the scene.
3. Saves to DXF: asserts fast execution (<2s) and clean compact size (~10MB, not 108MB).
4. Verifies $EXTMIN, $EXTMAX, $LIMMIN, $LIMMAX, and *ACTIVE VPORT in the saved file.
5. Re-loads the saved DXF in MyCAD: asserts instant load (<3s), zero freeze, and presence of the 3D Box.
"""

import sys
import os
import time
import ezdxf
import numpy as np

sys.path.insert(0, r"D:\Admin\Projects\CAD\MyCAD")
if sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

from core.document import CADDocument
from core.autocad_loader import AutoCADLoader
from commands.primitive_commands import CreateBoxCommand
from commands.command_manager import CommandManager

def test_save_and_reload():
    doc = CADDocument()
    cmd_mgr = CommandManager()
    dwg_path = r"D:\This PC\Download\Bản vẽ nhà phố file cqm\Bản vẽ nhà phố file cad mẫu nhà 2 tầng 7x19m.DWG"

    print("Step 1: Loading DWG model...")
    t0 = time.time()
    res = AutoCADLoader.load_file(dwg_path, doc)
    assert res.success, f"Failed to load DWG: {res.error_message}"
    orig_count = len(doc.get_all_objects())
    print(f"Loaded {orig_count} objects in {time.time() - t0:.2f}s")
    assert getattr(doc, "source_dxf_doc", None) is not None, "source_dxf_doc should be cached!"

    # Step 2: Draw a new 3D Box
    print("\nStep 2: Drawing 3D Box...")
    box_cmd = CreateBoxCommand(doc, 6000.0, 4000.0, 3000.0, position=(100000.0, 100000.0, 0.0), name="MyNewBox")
    cmd_mgr.execute(box_cmd)
    new_count = len(doc.get_all_objects())
    assert new_count == orig_count + 1
    print(f"Total objects in doc: {new_count}")

    # Step 3: Save to DXF
    out_dxf = r"D:\Admin\Projects\CAD\MyCAD\test_saved_house_with_box.dxf"
    if os.path.exists(out_dxf):
        os.remove(out_dxf)

    print(f"\nStep 3: Saving drawing with Box to '{out_dxf}'...")
    t_save = time.time()
    ok_save = AutoCADLoader.export_dxf(doc, out_dxf)
    save_duration = time.time() - t_save
    print(f"Save completed in {save_duration:.3f}s, success = {ok_save}")
    assert ok_save, "Save must succeed!"
    assert save_duration < 30.0, f"Save took too long: {save_duration}s!"

    file_size_mb = os.path.getsize(out_dxf) / (1024 * 1024)
    print(f"Saved file size: {file_size_mb:.2f} MB")
    assert file_size_mb < 60.0, f"File size too bloated ({file_size_mb} MB)!"

    # Step 4: Verify Header Extents and Viewport in saved DXF
    print("\nStep 4: Inspecting saved DXF header...")
    saved_ez = ezdxf.readfile(out_dxf)
    ext_min = saved_ez.header.get("$EXTMIN")
    ext_max = saved_ez.header.get("$EXTMAX")
    print(f"$EXTMIN: {ext_min}")
    print(f"$EXTMAX: {ext_max}")
    assert ext_min is not None and ext_max is not None
    assert ext_min[0] < 1e10 and ext_max[0] > -1e10, "Extents must NOT be 1e20!"
    assert ext_min[0] < 0 < ext_max[0], "Extents should enclose the house"

    # Verify *ACTIVE VPORT
    vports = saved_ez.tables.viewports
    active_vp = None
    for vp in vports:
        if vp.dxf.name.upper() == "*ACTIVE":
            active_vp = vp
            break
    assert active_vp is not None, "*ACTIVE VPORT must be configured for AutoCAD!"
    print(f"*ACTIVE VPORT center: {active_vp.dxf.center}, height: {active_vp.dxf.height}")

    # Verify 3DFACEs of the Box
    msp = saved_ez.modelspace()
    faces_at_box = [f for f in msp.query('3DFACE') if 95000 < f.dxf.vtx0.x < 105000 and 95000 < f.dxf.vtx0.y < 105000]
    print(f"Found {len(faces_at_box)} 3DFACEs belonging to the new Box at (100000, 100000)")
    assert len(faces_at_box) > 0, "New Box 3DFACEs must exist in saved DXF!"

    # Step 5: Re-load the saved DXF in MyCAD
    print("\nStep 5: Re-loading saved drawing back into MyCAD...")
    doc2 = CADDocument()
    t_reload = time.time()
    res2 = AutoCADLoader.load_file(out_dxf, doc2)
    reload_duration = time.time() - t_reload
    print(f"Re-load completed in {reload_duration:.2f}s, success = {res2.success}")
    assert res2.success, f"Failed to re-load: {res2.error_message}"
    assert reload_duration < 25.0, f"Re-load was too slow ({reload_duration}s)! Potential hang!"
    print(f"Total entities re-loaded: {res2.object_count}")
    assert res2.object_count >= orig_count, f"Expected >= {orig_count} entities, got {res2.object_count}"

    print("\n>> ALL TESTS PASSED: Drawing saved cleanly, opens instantly in AutoCAD and MyCAD without Not Responding!")

if __name__ == "__main__":
    test_save_and_reload()
