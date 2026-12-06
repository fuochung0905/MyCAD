"""
Verification script for MyCAD C++ Core and C++ Entity extension.
Run by build_all_cpp.bat to validate compilation and Python integration.
"""
import sys
import os
from pathlib import Path

# Ensure MyCAD root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

def run_tests():
    print("=" * 65)
    print("  MyCAD C++ <-> Python Integration Verification")
    print("=" * 65)
    all_passed = True

    # 1. Verify cad_core.dll via ComputationEngine
    print("\n[1/3] Testing C++ Core Engine (cad_core.dll)...")
    try:
        from core.computation_engine import ComputationEngine
        engine = ComputationEngine()
        status = engine.get_status()
        active = engine.is_cpp_active()
        print(f"      Backend: {status.get('backend', 'Unknown')}")
        print(f"      Version: {status.get('version', 'Unknown')}")
        print(f"      DLL Path: {status.get('dll_path', 'Unknown')}")
        print(f"      C++ Active: {active}")

        if not active:
            print("      [FAIL] C++ Engine is not active (fell back to Python)")
            all_passed = False
        else:
            # Test generate_box
            mesh = engine.generate_box(10.0, 20.0, 30.0)
            if mesh and hasattr(mesh, 'vertices') and len(mesh.vertices) > 0:
                print(f"      [OK] generate_box(10, 20, 30) -> {len(mesh.vertices)} vertices, {len(mesh.triangles)} triangles")
            else:
                print("      [FAIL] generate_box failed to return valid mesh")
                all_passed = False
    except Exception as e:
        print(f"      [ERROR] Testing cad_core.dll failed: {e}")
        all_passed = False

    # 2. Verify cad_entities_cpp.pyd
    print("\n[2/3] Testing C++ ObjectARX Entity Extension (cad_entities_cpp.pyd)...")
    try:
        import cad_entities_cpp
        symbols = [s for s in dir(cad_entities_cpp) if not s.startswith("_")]
        print(f"      Exported Symbols: {len(symbols)} classes/functions")
        
        # Test basic types
        v1 = cad_entities_cpp.Vec3(1.0, 2.0, 3.0)
        v2 = cad_entities_cpp.Vec3(4.0, 5.0, 6.0)
        v_sum = v1 + v2
        assert abs(v_sum.x - 5.0) < 1e-4 and abs(v_sum.y - 7.0) < 1e-4, "Vec3 addition mismatch"
        print("      [OK] Vec3 math operations verified")

        # Test Line entity
        line = cad_entities_cpp.AcDbLine(v1, v2)
        assert abs(line.length() - (v2 - v1).length()) < 1e-4, "Line length mismatch"
        print(f"      [OK] AcDbLine created, length = {line.length():.2f}")

        # Test 3dSolid (OCCT B-Rep support)
        solid = cad_entities_cpp.AcDb3dSolid("Box", 10.0, 20.0, 30.0)
        vol = solid.volume()
        assert abs(vol - 6000.0) < 1e-2, f"Expected 6000, got {vol}"
        subshapes = solid.subshapes()
        assert subshapes.get("faces", 0) == 6, f"Expected 6 faces, got {subshapes}"
        print(f"      [OK] AcDb3dSolid (Box 10x20x30): volume={vol}, faces={subshapes.get('faces')}, solids={subshapes.get('solids')}")

        # Test Extruded Surface
        ext_surf = cad_entities_cpp.AcDbExtrudedSurface()
        ext_surf.height = 50.0
        assert ext_surf.height == 50.0, "Surface height mismatch"
        print(f"      [OK] AcDbExtrudedSurface verified")

        # Test SubDMesh
        mesh_obj = cad_entities_cpp.AcDbSubDMesh(
            [cad_entities_cpp.Vec3(0,0,0), cad_entities_cpp.Vec3(1,0,0), cad_entities_cpp.Vec3(0,1,0)],
            [[0, 1, 2]]
        )
        assert len(mesh_obj.vertices) == 3 and len(mesh_obj.faces) == 1
        print(f"      [OK] AcDbSubDMesh verified ({len(mesh_obj.vertices)} verts, {len(mesh_obj.faces)} faces)")

    except Exception as e:
        print(f"      [ERROR] Testing cad_entities_cpp.pyd failed: {e}")
        import traceback
        traceback.print_exc()
        all_passed = False

    # 3. Verify file deployment locations
    print("\n[3/3] Checking Deployment Integrity...")
    expected_files = [
        PROJECT_ROOT / "cad_core.dll",
        PROJECT_ROOT / "core" / "cad_core.dll",
        PROJECT_ROOT / "cpp_core" / "bin" / "cad_core.dll",
        PROJECT_ROOT / "cad_entities_cpp.pyd",
        PROJECT_ROOT / "core" / "cad_entities_cpp.pyd",
        PROJECT_ROOT / "core" / "domain" / "cad_entities_cpp.pyd",
        PROJECT_ROOT / "cpp_core" / "bin" / "cad_entities_cpp.pyd",
    ]
    all_files_exist = True
    for p in expected_files:
        rel = p.relative_to(PROJECT_ROOT)
        if p.exists():
            size_kb = p.stat().st_size / 1024
            print(f"      [FOUND] {str(rel):<38} ({size_kb:.1f} KB)")
        else:
            print(f"      [MISSING] {str(rel):<38}")
            all_files_exist = False
    
    if not all_files_exist:
        all_passed = False

    print("\n" + "=" * 65)
    if all_passed:
        print("  ALL VERIFICATION CHECKS PASSED (100% OPERATIONAL)")
        print("=" * 65)
        return 0
    else:
        print("  SOME CHECKS FAILED - PLEASE REVIEW LOGS ABOVE")
        print("=" * 65)
        return 1

if __name__ == "__main__":
    sys.exit(run_tests())
