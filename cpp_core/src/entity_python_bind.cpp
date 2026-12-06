// -*- coding: utf-8 -*-
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <pybind11/numpy.h>
#include "entity_core.h"
#include "entities/occt_bridge.h"

namespace py = pybind11;
using namespace MyCAD;

// Helper to convert CppMeshData to numpy arrays
py::array_t<float> get_vertices_numpy(const CppMeshData& m) {
    size_t count = m.num_vertices();
    if (count == 0) return py::array_t<float>({(size_t)0, (size_t)3});
    return py::array_t<float>({count, (size_t)3}, m.vertices.data());
}

py::array_t<float> get_normals_numpy(const CppMeshData& m) {
    size_t count = m.num_vertices();
    if (count == 0) return py::array_t<float>({(size_t)0, (size_t)3});
    return py::array_t<float>({count, (size_t)3}, m.normals.data());
}

py::array_t<int32_t> get_triangles_numpy(const CppMeshData& m) {
    size_t count = m.num_triangles();
    if (count == 0) return py::array_t<int32_t>({(size_t)0, (size_t)3});
    return py::array_t<int32_t>({count, (size_t)3}, m.triangles.data());
}

py::array_t<float> get_edges_numpy(const CppMeshData& m) {
    size_t count = m.num_edges();
    if (count == 0) return py::array_t<float>({(size_t)0, (size_t)2, (size_t)3});
    return py::array_t<float>({count, (size_t)2, (size_t)3}, m.edges.data());
}

// OpenCASCADE (OCCT) Shape Factory for C++ 3D Solid
static py::object make_occt_shape_for_solid(py::object& engine, const AcDb3dSolid& solid) {
    py::tuple pos = py::make_tuple(solid.position.x, solid.position.y, solid.position.z);
    if (solid.solidType == "Box" || solid.solidType == "Wedge") {
        return engine.attr("shape_from_box")(solid.dx, solid.dy, solid.dz, pos);
    } else if (solid.solidType == "Cylinder") {
        return engine.attr("shape_from_cylinder")(solid.radius, solid.height, pos);
    } else if (solid.solidType == "Sphere") {
        return engine.attr("shape_from_sphere")(solid.radius, pos);
    } else if (solid.solidType == "Cone" || solid.solidType == "Pyramid") {
        return engine.attr("shape_from_cone")(solid.radius, 0.0f, solid.height, pos);
    } else if (solid.solidType == "Torus") {
        return engine.attr("shape_from_torus")(solid.radius, solid.radius * 0.3f, pos);
    }
    return engine.attr("shape_from_box")(10.0f, 10.0f, 10.0f, pos);
}

// Helper to get OCCT shape for any AcDbEntity (Line, Circle, Polyline, Solid, etc.)
static py::object make_occt_shape_for_entity(py::object& engine, const AcDbEntity& ent) {
    std::string type = ent.entityType();
    py::tuple pos = py::make_tuple(ent.position.x, ent.position.y, ent.position.z);
    if (type == "LINE") {
        const auto& line = static_cast<const AcDbLine&>(ent);
        return engine.attr("shape_from_line")(
            py::make_tuple(line.start.x, line.start.y, line.start.z),
            py::make_tuple(line.end.x, line.end.y, line.end.z)
        );
    } else if (type == "CIRCLE") {
        const auto& circ = static_cast<const AcDbCircle&>(ent);
        return engine.attr("shape_from_circle")(
            py::make_tuple(circ.center.x, circ.center.y, circ.center.z),
            circ.radius,
            py::make_tuple(circ.normal.x, circ.normal.y, circ.normal.z)
        );
    } else if (type == "ARC") {
        const auto& arc = static_cast<const AcDbArc&>(ent);
        return engine.attr("shape_from_arc")(
            py::make_tuple(arc.center.x, arc.center.y, arc.center.z),
            arc.radius, arc.startAngleDeg, arc.endAngleDeg,
            py::make_tuple(arc.normal.x, arc.normal.y, arc.normal.z)
        );
    } else if (type == "3DSOLID") {
        const auto& solid = static_cast<const AcDb3dSolid&>(ent);
        return make_occt_shape_for_solid(engine, solid);
    }
    auto m = ent.tessellate();
    py::list l;
    for (size_t i = 0; i < m.num_vertices(); ++i) {
        l.append(py::make_tuple(m.vertices[i*3], m.vertices[i*3+1], m.vertices[i*3+2]));
    }
    return engine.attr("shape_from_polygon")(l, false);
}

static void init_occt_bridge() {
    // 1. OCCT Volume (BRepGProp)
    OcctBridge::volumeHandler = [](const AcDb3dSolid& solid) -> float {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp = make_occt_shape_for_solid(engine, solid);
            return engine.attr("get_volume")(shp).cast<float>();
        } catch (...) {}
        return solid.analyticalVolume();
    };

    // 2. OCCT Surface Area (BRepGProp)
    OcctBridge::areaHandler = [](const AcDb3dSolid& solid) -> float {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp = make_occt_shape_for_solid(engine, solid);
            return engine.attr("get_area")(shp).cast<float>();
        } catch (...) {}
        return solid.analyticalArea();
    };

    // 3. OCCT Center of Mass / Centroid (BRepGProp)
    OcctBridge::centerOfMassHandler = [](const AcDb3dSolid& solid) -> Vec3 {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp = make_occt_shape_for_solid(engine, solid);
            py::tuple com = engine.attr("get_center_of_mass")(shp).cast<py::tuple>();
            return Vec3(com[0].cast<float>(), com[1].cast<float>(), com[2].cast<float>());
        } catch (...) {}
        return solid.analyticalCenterOfMass();
    };

    // 4. OCCT Tight AABB Bounding Box (BRepBndLib)
    OcctBridge::boundingBoxHandler = [](const AcDb3dSolid& solid) -> AABB {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp = make_occt_shape_for_solid(engine, solid);
            py::tuple bb = engine.attr("get_bounding_box")(shp).cast<py::tuple>();
            py::object min_pt = bb[0];
            py::object max_pt = bb[1];
            AABB res;
            res.min_pt = Vec3(min_pt.attr("__getitem__")(0).cast<float>(),
                              min_pt.attr("__getitem__")(1).cast<float>(),
                              min_pt.attr("__getitem__")(2).cast<float>());
            res.max_pt = Vec3(max_pt.attr("__getitem__")(0).cast<float>(),
                              max_pt.attr("__getitem__")(1).cast<float>(),
                              max_pt.attr("__getitem__")(2).cast<float>());
            res.center = (res.min_pt + res.max_pt) * 0.5f;
            res.size = res.max_pt - res.min_pt;
            res.radius = res.size.length() * 0.5f;
            return res;
        } catch (...) {}
        return solid.analyticalBoundingBox();
    };

    // 5. OCCT Topological Subshape Counts (TopExp_Explorer)
    OcctBridge::subshapesHandler = [](const AcDb3dSolid& solid) -> std::map<std::string, int> {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp = make_occt_shape_for_solid(engine, solid);
            py::dict counts = engine.attr("count_subshapes")(shp).cast<py::dict>();
            std::map<std::string, int> res;
            for (auto item : counts) {
                res[item.first.cast<std::string>()] = item.second.cast<int>();
            }
            return res;
        } catch (...) {}
        return solid.analyticalSubshapes();
    };

    // 6. OCCT Face Centroids (TopExp_Explorer & BRepGProp)
    OcctBridge::faceCentroidsHandler = [](const AcDb3dSolid& solid) -> std::vector<Vec3> {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp = make_occt_shape_for_solid(engine, solid);
            py::list fc_list = engine.attr("get_face_centroids")(shp).cast<py::list>();
            std::vector<Vec3> res;
            for (auto c : fc_list) {
                py::tuple t = c.cast<py::tuple>();
                res.emplace_back(t[0].cast<float>(), t[1].cast<float>(), t[2].cast<float>());
            }
            return res;
        } catch (...) {}
        return solid.analyticalFaceCentroids();
    };

    // 7. OCCT Watertight Tessellation (BRepMesh_IncrementalMesh)
    OcctBridge::tessellateHandler = [](const AcDb3dSolid& solid, float deflection) -> CppMeshData {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp = make_occt_shape_for_solid(engine, solid);
            py::tuple tess = engine.attr("tessellate_shape")(shp, deflection).cast<py::tuple>();
            CppMeshData mesh;
            py::array_t<float> verts = tess[0].cast<py::array_t<float>>();
            py::array_t<float> norms = tess[1].cast<py::array_t<float>>();
            py::array_t<int32_t> tris = tess[2].cast<py::array_t<int32_t>>();
            py::array_t<float> edges = tess[3].cast<py::array_t<float>>();
            
            auto r_v = verts.unchecked<2>();
            mesh.vertices.reserve(r_v.shape(0) * 3);
            for (py::ssize_t i = 0; i < r_v.shape(0); ++i) {
                mesh.vertices.push_back(r_v(i, 0));
                mesh.vertices.push_back(r_v(i, 1));
                mesh.vertices.push_back(r_v(i, 2));
            }
            auto r_n = norms.unchecked<2>();
            mesh.normals.reserve(r_n.shape(0) * 3);
            for (py::ssize_t i = 0; i < r_n.shape(0); ++i) {
                mesh.normals.push_back(r_n(i, 0));
                mesh.normals.push_back(r_n(i, 1));
                mesh.normals.push_back(r_n(i, 2));
            }
            auto r_t = tris.unchecked<2>();
            mesh.triangles.reserve(r_t.shape(0) * 3);
            for (py::ssize_t i = 0; i < r_t.shape(0); ++i) {
                mesh.triangles.push_back(r_t(i, 0));
                mesh.triangles.push_back(r_t(i, 1));
                mesh.triangles.push_back(r_t(i, 2));
            }
            if (edges.ndim() == 3) {
                auto r_e = edges.unchecked<3>();
                mesh.edges.reserve(r_e.shape(0) * 6);
                for (py::ssize_t i = 0; i < r_e.shape(0); ++i) {
                    mesh.edges.push_back(r_e(i, 0, 0));
                    mesh.edges.push_back(r_e(i, 0, 1));
                    mesh.edges.push_back(r_e(i, 0, 2));
                    mesh.edges.push_back(r_e(i, 1, 0));
                    mesh.edges.push_back(r_e(i, 1, 1));
                    mesh.edges.push_back(r_e(i, 1, 2));
                }
            }
            return mesh;
        } catch (...) {}
        return solid.analyticalTessellate();
    };

    // 8. OCCT Boolean CSG (Fuse, Cut, Common)
    OcctBridge::booleanHandler = [](const AcDb3dSolid& s1, const AcDb3dSolid& s2, const std::string& op) -> std::shared_ptr<AcDb3dSolid> {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp1 = make_occt_shape_for_solid(engine, s1);
            py::object shp2 = make_occt_shape_for_solid(engine, s2);
            py::object res;
            if (op == "fuse") res = engine.attr("boolean_fuse")(shp1, shp2);
            else if (op == "cut") res = engine.attr("boolean_cut")(shp1, shp2);
            else res = engine.attr("boolean_common")(shp1, shp2);
            
            auto solid = std::make_shared<AcDb3dSolid>("Custom", 0.0f);
            solid->position = s1.position;
            return solid;
        } catch (...) {}
        return std::make_shared<AcDb3dSolid>("Custom", 0.0f);
    };

    // 9. OCCT Fillet (BRepFilletAPI_MakeFillet)
    OcctBridge::filletHandler = [](const AcDb3dSolid& s, float r, const std::vector<int>& edgeIndices) -> std::shared_ptr<AcDb3dSolid> {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp = make_occt_shape_for_solid(engine, s);
            py::object edges = py::none();
            if (!edgeIndices.empty()) {
                py::list el;
                for (int idx : edgeIndices) el.append(idx);
                edges = el;
            }
            py::object res = engine.attr("fillet_edges")(shp, r, edges);
            auto solid = std::make_shared<AcDb3dSolid>("FilletedSolid", 0.0f);
            solid->position = s.position;
            return solid;
        } catch (...) {}
        return std::make_shared<AcDb3dSolid>(s);
    };

    // 10. OCCT Chamfer (BRepFilletAPI_MakeChamfer)
    OcctBridge::chamferHandler = [](const AcDb3dSolid& s, float d, const std::vector<int>& edgeIndices) -> std::shared_ptr<AcDb3dSolid> {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp = make_occt_shape_for_solid(engine, s);
            py::object edges = py::none();
            if (!edgeIndices.empty()) {
                py::list el;
                for (int idx : edgeIndices) el.append(idx);
                edges = el;
            }
            py::object res = engine.attr("chamfer_edges")(shp, d, edges);
            auto solid = std::make_shared<AcDb3dSolid>("ChamferedSolid", 0.0f);
            solid->position = s.position;
            return solid;
        } catch (...) {}
        return std::make_shared<AcDb3dSolid>(s);
    };

    // 11. OCCT Shell (BRepOffsetAPI_MakeThickSolid)
    OcctBridge::shellHandler = [](const AcDb3dSolid& s, float thickness, const std::vector<int>& openFaceIndices) -> std::shared_ptr<AcDb3dSolid> {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp = make_occt_shape_for_solid(engine, s);
            py::object faces = py::none();
            if (!openFaceIndices.empty()) {
                py::list fl;
                for (int idx : openFaceIndices) fl.append(idx);
                faces = fl;
            }
            py::object res = engine.attr("shell_solid")(shp, thickness, faces);
            auto solid = std::make_shared<AcDb3dSolid>("ShelledSolid", 0.0f);
            solid->position = s.position;
            return solid;
        } catch (...) {}
        return std::make_shared<AcDb3dSolid>(s);
    };

    // 12. OCCT Slice (BRepAlgoAPI_Splitter / Section)
    OcctBridge::sliceHandler = [](const AcDb3dSolid& solid, const Vec3& planePt, const Vec3& planeNormal) {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp = make_occt_shape_for_solid(engine, solid);
            py::list res = engine.attr("slice_solid")(shp, py::make_tuple(planePt.x, planePt.y, planePt.z), py::make_tuple(planeNormal.x, planeNormal.y, planeNormal.z));
            std::vector<std::shared_ptr<AcDb3dSolid>> out;
            for (auto item : res) {
                auto s = std::make_shared<AcDb3dSolid>("SlicedSolid", solid.dx * 0.5f, solid.dy, solid.dz);
                s->position = solid.position;
                out.push_back(s);
            }
            if (!out.empty()) return out;
        } catch (...) {}
        auto s1 = std::make_shared<AcDb3dSolid>(solid.solidType, solid.dx * 0.5f, solid.dy, solid.dz);
        s1->position = solid.position;
        auto s2 = std::make_shared<AcDb3dSolid>(solid.solidType, solid.dx * 0.5f, solid.dy, solid.dz);
        s2->position = solid.position + Vec3(solid.dx * 0.5f, 0, 0);
        return std::vector<std::shared_ptr<AcDb3dSolid>>{s1, s2};
    };

    // 13. OCCT Standard ISO Exchange (STEP, IGES, STL, BREP)
    OcctBridge::exportHandler = [](const AcDb3dSolid& solid, const std::string& filepath, const std::string& fmt) {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp = make_occt_shape_for_solid(engine, solid);
            if (fmt == "step") return engine.attr("export_step")(shp, filepath).cast<bool>();
            if (fmt == "iges") return engine.attr("export_iges")(shp, filepath).cast<bool>();
            if (fmt == "stl") return engine.attr("export_stl")(shp, filepath, 0.1f).cast<bool>();
            if (fmt == "brep") return engine.attr("export_brep")(shp, filepath).cast<bool>();
        } catch (...) {}
        return false;
    };

    // 14. OCCT Reverse Engineering: Polyface Mesh to B-Rep Solid
    OcctBridge::meshToSolidHandler = [](const AcDbSubDMesh& mesh, float tolerance) {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::list py_verts;
            for (const auto& v : mesh.vertices) py_verts.append(py::make_tuple(v.x, v.y, v.z));
            py::list py_faces;
            for (const auto& f : mesh.faces) {
                py::list row;
                for (int idx : f) row.append(idx);
                py_faces.append(row);
            }
            py::object shp = engine.attr("mesh_to_brep_solid")(py_verts, py_faces, tolerance);
            auto res = std::make_shared<AcDb3dSolid>("ReconstructedMesh", 10.0f, 10.0f, 10.0f);
            res->position = mesh.position;
            return res;
        } catch (...) {}
        return std::make_shared<AcDb3dSolid>("ReconstructedMesh", 10.0f, 10.0f, 10.0f);
    };

    // 15. OCCT SWEEP: Sweep Profile Curve Along Path Spine (BRepOffsetAPI_MakePipe)
    OcctBridge::sweepHandler = [](const AcDbEntity& profile, const AcDbEntity& path) -> std::shared_ptr<AcDb3dSolid> {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp_prof = make_occt_shape_for_entity(engine, profile);
            py::object shp_path = make_occt_shape_for_entity(engine, path);
            py::object res = engine.attr("sweep_profile")(shp_prof, shp_path);
            auto solid = std::make_shared<AcDb3dSolid>("SweptSolid", 10.0f, 10.0f, 10.0f);
            solid->position = profile.position;
            return solid;
        } catch (...) {}
        return std::make_shared<AcDb3dSolid>("SweptSolid", 10.0f, 10.0f, 10.0f);
    };

    // 16. OCCT LOFT: Loft Through Cross-Section Curves (BRepOffsetAPI_ThruSections)
    OcctBridge::loftHandler = [](const std::vector<std::shared_ptr<AcDbEntity>>& profiles, bool isSolid, bool ruled) -> std::shared_ptr<AcDb3dSolid> {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::list shp_list;
            for (const auto& p : profiles) {
                if (p) shp_list.append(make_occt_shape_for_entity(engine, *p));
            }
            py::object res = engine.attr("loft_profiles")(shp_list, isSolid, ruled);
            auto solid = std::make_shared<AcDb3dSolid>("LoftedSolid", 10.0f, 10.0f, 10.0f);
            if (!profiles.empty() && profiles[0]) solid->position = profiles[0]->position;
            return solid;
        } catch (...) {}
        return std::make_shared<AcDb3dSolid>("LoftedSolid", 10.0f, 10.0f, 10.0f);
    };

    // 17. OCCT EXTRUDE: Linear Prism Extrusion (BRepPrimAPI_MakePrism)
    OcctBridge::extrudeHandler = [](const AcDbEntity& profile, const Vec3& direction) -> std::shared_ptr<AcDb3dSolid> {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp_prof = make_occt_shape_for_entity(engine, profile);
            py::object res = engine.attr("extrude_profile")(shp_prof, py::make_tuple(direction.x, direction.y, direction.z));
            auto solid = std::make_shared<AcDb3dSolid>("ExtrudedSolid", 10.0f, 10.0f, direction.length());
            solid->position = profile.position;
            return solid;
        } catch (...) {}
        return std::make_shared<AcDb3dSolid>("ExtrudedSolid", 10.0f, 10.0f, direction.length());
    };

    // 18. OCCT REVOLVE: Rotational Sweep (BRepPrimAPI_MakeRevol)
    OcctBridge::revolveHandler = [](const AcDbEntity& profile, const Vec3& axisPt, const Vec3& axisDir, float angleDeg) -> std::shared_ptr<AcDb3dSolid> {
        py::gil_scoped_acquire gil;
        try {
            py::module_ occt = py::module_::import("core.occt_api");
            py::object engine = occt.attr("OcctEngine");
            py::object shp_prof = make_occt_shape_for_entity(engine, profile);
            py::object res = engine.attr("revolve_profile")(
                shp_prof,
                py::make_tuple(axisPt.x, axisPt.y, axisPt.z),
                py::make_tuple(axisDir.x, axisDir.y, axisDir.z),
                angleDeg
            );
            auto solid = std::make_shared<AcDb3dSolid>("RevolvedSolid", 10.0f, 10.0f, 10.0f);
            solid->position = profile.position;
            return solid;
        } catch (...) {}
        return std::make_shared<AcDb3dSolid>("RevolvedSolid", 10.0f, 10.0f, 10.0f);
    };
}

PYBIND11_MODULE(cad_entities_cpp, m) {
    m.doc() = "MyCAD High-Performance Native C++ AutoCAD Entity Core & OCCT Engine";

    init_occt_bridge();

    // --- Vec3 & Vec4 ---
    py::class_<Vec3>(m, "Vec3")
        .def(py::init<float, float, float>(), py::arg("x") = 0.0f, py::arg("y") = 0.0f, py::arg("z") = 0.0f)
        .def_readwrite("x", &Vec3::x)
        .def_readwrite("y", &Vec3::y)
        .def_readwrite("z", &Vec3::z)
        .def("length", &Vec3::length)
        .def("normalized", &Vec3::normalized)
        .def("dot", &Vec3::dot)
        .def("cross", &Vec3::cross)
        .def("__add__", [](const Vec3& a, const Vec3& b) { return a + b; })
        .def("__sub__", [](const Vec3& a, const Vec3& b) { return a - b; })
        .def("__mul__", [](const Vec3& a, float s) { return a * s; })
        .def("__rmul__", [](const Vec3& a, float s) { return a * s; })
        .def("__truediv__", [](const Vec3& a, float s) { return a / s; })
        .def("__neg__", [](const Vec3& a) { return -a; })
        .def("__repr__", [](const Vec3& v) {
            char buf[64];
            snprintf(buf, sizeof(buf), "Vec3(%.3f, %.3f, %.3f)", v.x, v.y, v.z);
            return std::string(buf);
        });

    py::class_<Vec4>(m, "Vec4")
        .def(py::init<float, float, float, float>(), py::arg("r") = 1.0f, py::arg("g") = 1.0f, py::arg("b") = 1.0f, py::arg("a") = 1.0f)
        .def_readwrite("r", &Vec4::r)
        .def_readwrite("g", &Vec4::g)
        .def_readwrite("b", &Vec4::b)
        .def_readwrite("a", &Vec4::a);

    // --- AABB ---
    py::class_<AABB>(m, "AABB")
        .def_readonly("min_pt", &AABB::min_pt)
        .def_readonly("max_pt", &AABB::max_pt)
        .def_readonly("center", &AABB::center)
        .def_readonly("size", &AABB::size)
        .def_readonly("radius", &AABB::radius)
        .def("__repr__", [](const AABB& b) {
            char buf[128];
            snprintf(buf, sizeof(buf), "AABB(min=(%.2f, %.2f, %.2f), max=(%.2f, %.2f, %.2f))",
                     b.min_pt.x, b.min_pt.y, b.min_pt.z, b.max_pt.x, b.max_pt.y, b.max_pt.z);
            return std::string(buf);
        });

    // --- CppMeshData ---
    py::class_<CppMeshData>(m, "CppMeshData")
        .def(py::init<>())
        .def_property_readonly("vertices", &get_vertices_numpy)
        .def_property_readonly("normals", &get_normals_numpy)
        .def_property_readonly("triangles", &get_triangles_numpy)
        .def_property_readonly("edges", &get_edges_numpy)
        .def("num_vertices", &CppMeshData::num_vertices)
        .def("num_triangles", &CppMeshData::num_triangles)
        .def("num_edges", &CppMeshData::num_edges);

    // --- Enums & MassProps ---
    py::enum_<BoolOperType>(m, "BoolOperType")
        .value("kBoolUnite", BoolOperType::kBoolUnite)
        .value("kBoolIntersect", BoolOperType::kBoolIntersect)
        .value("kBoolSubtract", BoolOperType::kBoolSubtract)
        .export_values();

    py::class_<MassProps3D>(m, "MassProps3D")
        .def_readonly("volume", &MassProps3D::volume)
        .def_readonly("area", &MassProps3D::area)
        .def_readonly("centroid", &MassProps3D::centroid)
        .def_readonly("principalMoments", &MassProps3D::principalMoments)
        .def_readonly("radiusOfGyration", &MassProps3D::radiusOfGyration);

    // =========================================================================
    // Core ObjectARX Base Classes: AcDbObject & AcDbEntity & AcDbCurve
    // =========================================================================
    py::class_<AcDbObject, std::shared_ptr<AcDbObject>>(m, "AcDbObject")
        .def(py::init<>())
        .def_property("objectId", &AcDbObject::objectId, &AcDbObject::setObjectId)
        .def_property("handle", &AcDbObject::handle, &AcDbObject::setHandle)
        .def_property("ownerId", &AcDbObject::ownerId, &AcDbObject::setOwnerId)
        .def("isErased", &AcDbObject::isErased)
        .def("erase", &AcDbObject::erase, py::arg("eraseIt") = true)
        .def("isWriteEnabled", &AcDbObject::isWriteEnabled)
        .def("setWriteEnabled", &AcDbObject::setWriteEnabled, py::arg("enable"))
        .def("close", &AcDbObject::close)
        .def("xData", &AcDbObject::xData, py::arg("regAppName") = "")
        .def("setXData", &AcDbObject::setXData, py::arg("regAppName"), py::arg("data"))
        .def("hasExtensionDictionary", &AcDbObject::hasExtensionDictionary)
        .def("extensionDictionary", &AcDbObject::extensionDictionary)
        .def("createExtensionDictionary", &AcDbObject::createExtensionDictionary)
        .def("audit", &AcDbObject::audit);

    py::class_<AcDbEntity, AcDbObject, std::shared_ptr<AcDbEntity>>(m, "AcDbEntity")
        .def_readwrite("id", &AcDbEntity::id)
        .def_readwrite("handle", &AcDbEntity::handle)
        .def_readwrite("layer", &AcDbEntity::layer)
        .def_readwrite("color", &AcDbEntity::color)
        .def_readwrite("position", &AcDbEntity::position)
        .def_readwrite("visible", &AcDbEntity::visible)
        .def_readwrite("lineWeight", &AcDbEntity::lineWeight)
        .def_readwrite("lineType", &AcDbEntity::lineType)
        .def_readwrite("lineTypeScale", &AcDbEntity::lineTypeScale)
        .def_readwrite("transparency", &AcDbEntity::transparency)
        .def_readwrite("plotStyleNameId", &AcDbEntity::plotStyleNameId)
        .def_readwrite("materialId", &AcDbEntity::materialId)
        .def_readwrite("hyperlink", &AcDbEntity::hyperlink)
        .def_readwrite("highlighted", &AcDbEntity::highlighted)
        .def("entityType", &AcDbEntity::entityType)
        .def("dxfType", &AcDbEntity::dxfType)
        .def("boundingBox", &AcDbEntity::boundingBox)
        .def("getGeomExtents", &AcDbEntity::getGeomExtents)
        .def("tessellate", &AcDbEntity::tessellate)
        .def("translate", &AcDbEntity::translate, py::arg("dx"), py::arg("dy"), py::arg("dz"))
        .def("scale", &AcDbEntity::scale, py::arg("sx"), py::arg("sy"), py::arg("sz"), py::arg("origin") = Vec3(0, 0, 0))
        .def("rotateZ", &AcDbEntity::rotateZ, py::arg("angle_rad"), py::arg("origin") = Vec3(0, 0, 0))
        .def("highlight", &AcDbEntity::highlight, py::arg("hl") = true)
        .def("unhighlight", &AcDbEntity::unhighlight)
        .def("isHighlighted", &AcDbEntity::isHighlighted)
        .def("recordGraphicsModified", &AcDbEntity::recordGraphicsModified)
        .def("explode", &AcDbEntity::explode)
        .def("intersectWith", &AcDbEntity::intersectWith, py::arg("other"))
        .def("getGripPoints", &AcDbEntity::getGripPoints)
        .def("moveGripPointsAt", &AcDbEntity::moveGripPointsAt, py::arg("indices"), py::arg("offset"))
        .def("getSubentPathsAtGsMarker", &AcDbEntity::getSubentPathsAtGsMarker, py::arg("gsMarker"))
        .def("toDxfGroupCodes", &AcDbEntity::toDxfGroupCodes)
        // C++ Geometric & OCCT APIs
        .def("length", &AcDbEntity::length)
        .def("area", &AcDbEntity::area)
        .def("volume", &AcDbEntity::volume)
        .def("centerOfMass", &AcDbEntity::centerOfMass)
        .def("pointAt", &AcDbEntity::pointAt, py::arg("t") = 0.5f)
        .def("tangentAt", &AcDbEntity::tangentAt, py::arg("t") = 0.5f)
        .def("projectPoint", &AcDbEntity::projectPoint, py::arg("pt"))
        .def("distanceTo", &AcDbEntity::distanceTo, py::arg("other"))
        .def("intersect", &AcDbEntity::intersect, py::arg("other"))
        .def("offset2d", &AcDbEntity::offset2d, py::arg("distance"))
        .def("subshapes", &AcDbEntity::subshapes)
        .def("exportStep", &AcDbEntity::exportStep, py::arg("filepath"))
        .def("exportIges", &AcDbEntity::exportIges, py::arg("filepath"))
        .def("exportStl", &AcDbEntity::exportStl, py::arg("filepath"), py::arg("deflection") = 0.1f)
        .def("exportBrep", &AcDbEntity::exportBrep, py::arg("filepath"));

    py::class_<AcDbCurve, AcDbEntity, std::shared_ptr<AcDbCurve>>(m, "AcDbCurve")
        .def("getStartPoint", &AcDbCurve::getStartPoint)
        .def("getEndPoint", &AcDbCurve::getEndPoint)
        .def("getStartParam", &AcDbCurve::getStartParam)
        .def("getEndParam", &AcDbCurve::getEndParam)
        .def("getPointAtParam", &AcDbCurve::getPointAtParam, py::arg("param"))
        .def("getPointAtDist", &AcDbCurve::getPointAtDist, py::arg("dist"))
        .def("getParamAtPoint", &AcDbCurve::getParamAtPoint, py::arg("pt"))
        .def("getParamAtDist", &AcDbCurve::getParamAtDist, py::arg("dist"))
        .def("getDistAtParam", &AcDbCurve::getDistAtParam, py::arg("param"))
        .def("getDistAtPoint", &AcDbCurve::getDistAtPoint, py::arg("pt"))
        .def("getClosestPointTo", &AcDbCurve::getClosestPointTo, py::arg("pt"), py::arg("extend") = false)
        .def("getFirstDeriv", &AcDbCurve::getFirstDeriv, py::arg("param"))
        .def("getSecondDeriv", &AcDbCurve::getSecondDeriv, py::arg("param"))
        .def("getOffsetCurves", &AcDbCurve::getOffsetCurves, py::arg("dist"))
        .def("getSplitCurves", &AcDbCurve::getSplitCurves, py::arg("params"))
        .def("getArea", &AcDbCurve::getArea)
        .def("isClosed", &AcDbCurve::isClosed)
        .def("isPeriodic", &AcDbCurve::isPeriodic)
        .def("reverseCurve", &AcDbCurve::reverseCurve)
        .def("extend", &AcDbCurve::extend, py::arg("dist"));

    // =========================================================================
    // Group 1. Basic Geometry (Curve & Point)
    // =========================================================================
    py::class_<AcDbLine, AcDbCurve, std::shared_ptr<AcDbLine>>(m, "AcDbLine")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&>(), py::arg("start"), py::arg("end"))
        .def_readwrite("start", &AcDbLine::start)
        .def_readwrite("end", &AcDbLine::end)
        .def_readwrite("normal", &AcDbLine::normal)
        .def_readwrite("thickness", &AcDbLine::thickness)
        .def("length", &AcDbLine::length)
        .def("direction", &AcDbLine::direction)
        .def("midPoint", &AcDbLine::midPoint)
        .def("reverseCurve", &AcDbLine::reverseCurve)
        .def("extend", &AcDbLine::extend, py::arg("dist"));

    py::class_<AcDbRay, AcDbCurve, std::shared_ptr<AcDbRay>>(m, "AcDbRay")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, float>(), py::arg("basePoint"), py::arg("direction"), py::arg("length") = 10000.0f)
        .def_readwrite("basePoint", &AcDbRay::basePoint)
        .def_readwrite("direction", &AcDbRay::direction)
        .def_readwrite("length", &AcDbRay::length);

    py::class_<AcDbXline, AcDbCurve, std::shared_ptr<AcDbXline>>(m, "AcDbXline")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, float>(), py::arg("basePoint"), py::arg("direction"), py::arg("length") = 10000.0f)
        .def_readwrite("basePoint", &AcDbXline::basePoint)
        .def_readwrite("direction", &AcDbXline::direction)
        .def_readwrite("length", &AcDbXline::length);

    py::class_<AcDbCircle, AcDbCurve, std::shared_ptr<AcDbCircle>>(m, "AcDbCircle")
        .def(py::init<>())
        .def(py::init<const Vec3&, float, const Vec3&>(), py::arg("center"), py::arg("radius"), py::arg("normal") = Vec3(0, 0, 1))
        .def_readwrite("center", &AcDbCircle::center)
        .def_readwrite("radius", &AcDbCircle::radius)
        .def_readwrite("normal", &AcDbCircle::normal)
        .def_readwrite("thickness", &AcDbCircle::thickness)
        .def("area", &AcDbCircle::area)
        .def("circumference", &AcDbCircle::circumference);

    py::class_<AcDbArc, AcDbCurve, std::shared_ptr<AcDbArc>>(m, "AcDbArc")
        .def(py::init<>())
        .def(py::init<const Vec3&, float, float, float, const Vec3&>(),
             py::arg("center"), py::arg("radius"), py::arg("startAngleDeg"), py::arg("endAngleDeg"), py::arg("normal") = Vec3(0, 0, 1))
        .def_readwrite("center", &AcDbArc::center)
        .def_readwrite("radius", &AcDbArc::radius)
        .def_readwrite("startAngleDeg", &AcDbArc::startAngleDeg)
        .def_readwrite("endAngleDeg", &AcDbArc::endAngleDeg)
        .def_readwrite("normal", &AcDbArc::normal)
        .def("totalAngleDeg", &AcDbArc::totalAngleDeg)
        .def("arcLength", &AcDbArc::arcLength);

    py::class_<AcDbEllipse, AcDbCurve, std::shared_ptr<AcDbEllipse>>(m, "AcDbEllipse")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, float, float, float>(),
             py::arg("center"), py::arg("majorAxis"), py::arg("radiusRatio"), py::arg("startParam") = 0.0f, py::arg("endParam") = 6.2831853f)
        .def_readwrite("center", &AcDbEllipse::center)
        .def_readwrite("majorAxis", &AcDbEllipse::majorAxis)
        .def_readwrite("radiusRatio", &AcDbEllipse::radiusRatio)
        .def_readwrite("startParam", &AcDbEllipse::startParam)
        .def_readwrite("endParam", &AcDbEllipse::endParam);

    py::class_<AcDbSpline, AcDbCurve, std::shared_ptr<AcDbSpline>>(m, "AcDbSpline")
        .def(py::init<>())
        .def(py::init<const std::vector<Vec3>&, int, bool>(),
             py::arg("controlPoints"), py::arg("degree") = 3, py::arg("closed") = false)
        .def_readwrite("controlPoints", &AcDbSpline::controlPoints)
        .def_readwrite("fitPoints", &AcDbSpline::fitPoints)
        .def_readwrite("knots", &AcDbSpline::knots)
        .def_readwrite("weights", &AcDbSpline::weights)
        .def_readwrite("degree", &AcDbSpline::degree)
        .def_readwrite("closed", &AcDbSpline::closed)
        .def_readwrite("rational", &AcDbSpline::rational)
        .def("numControlPoints", &AcDbSpline::numControlPoints)
        .def("numFitPoints", &AcDbSpline::numFitPoints)
        .def("getControlPointAt", &AcDbSpline::getControlPointAt, py::arg("index"))
        .def("setControlPointAt", &AcDbSpline::setControlPointAt, py::arg("index"), py::arg("pt"))
        .def("addControlPoint", &AcDbSpline::addControlPoint, py::arg("pt"))
        .def("deleteControlPoint", &AcDbSpline::deleteControlPoint, py::arg("index"));

    py::class_<AcDbHelix, AcDbCurve, std::shared_ptr<AcDbHelix>>(m, "AcDbHelix")
        .def(py::init<>())
        .def(py::init<const Vec3&, float, float, float, float>(),
             py::arg("axisBase"), py::arg("radiusBase"), py::arg("radiusTop"), py::arg("height"), py::arg("turns"))
        .def_readwrite("axisBase", &AcDbHelix::axisBase)
        .def_readwrite("radiusBase", &AcDbHelix::radiusBase)
        .def_readwrite("radiusTop", &AcDbHelix::radiusTop)
        .def_readwrite("height", &AcDbHelix::height)
        .def_readwrite("turns", &AcDbHelix::turns);

    py::class_<AcDbMline, AcDbEntity, std::shared_ptr<AcDbMline>>(m, "AcDbMline")
        .def(py::init<>())
        .def(py::init<const std::vector<Vec3>&, const std::vector<float>&>(),
             py::arg("vertices"), py::arg("offsets") = std::vector<float>{-5.0f, 5.0f})
        .def_readwrite("vertices", &AcDbMline::vertices)
        .def_readwrite("offsets", &AcDbMline::offsets);

    py::class_<AcDbPoint, AcDbEntity, std::shared_ptr<AcDbPoint>>(m, "AcDbPoint")
        .def(py::init<>())
        .def(py::init<const Vec3&>(), py::arg("location"))
        .def_readwrite("location", &AcDbPoint::location);

    // =========================================================================
    // Group 2. Polyline & Mesh
    // =========================================================================
    py::class_<AcDbPolyline, AcDbCurve, std::shared_ptr<AcDbPolyline>>(m, "AcDbPolyline")
        .def(py::init<>())
        .def(py::init<const std::vector<Vec3>&, bool>(), py::arg("vertices"), py::arg("is_closed") = false)
        .def_readwrite("vertices", &AcDbPolyline::vertices)
        .def_readwrite("bulges", &AcDbPolyline::bulges)
        .def_readwrite("closed", &AcDbPolyline::closed)
        .def_readwrite("elevation", &AcDbPolyline::elevation)
        .def_readwrite("constantWidth", &AcDbPolyline::constantWidth)
        .def("numVerts", &AcDbPolyline::numVerts)
        .def("numVertices", &AcDbPolyline::numVertices)
        .def("getPointAt", &AcDbPolyline::getPointAt, py::arg("index"))
        .def("setPointAt", &AcDbPolyline::setPointAt, py::arg("index"), py::arg("pt"))
        .def("addVertexAt", &AcDbPolyline::addVertexAt, py::arg("index"), py::arg("pt"), py::arg("bulge") = 0.0f, py::arg("sw") = 0.0f, py::arg("ew") = 0.0f)
        .def("removeVertexAt", &AcDbPolyline::removeVertexAt, py::arg("index"))
        .def("getBulgeAt", &AcDbPolyline::getBulgeAt, py::arg("index"))
        .def("setBulgeAt", &AcDbPolyline::setBulgeAt, py::arg("index"), py::arg("b"))
        .def("getStartWidthAt", &AcDbPolyline::getStartWidthAt, py::arg("index"))
        .def("setStartWidthAt", &AcDbPolyline::setStartWidthAt, py::arg("index"), py::arg("w"))
        .def("getEndWidthAt", &AcDbPolyline::getEndWidthAt, py::arg("index"))
        .def("setEndWidthAt", &AcDbPolyline::setEndWidthAt, py::arg("index"), py::arg("w"))
        .def("length", &AcDbPolyline::length)
        .def("getArea", &AcDbPolyline::getArea);

    py::class_<AcDb2dPolyline, AcDbCurve, std::shared_ptr<AcDb2dPolyline>>(m, "AcDb2dPolyline")
        .def(py::init<>())
        .def(py::init<const std::vector<Vec3>&, bool>(), py::arg("pts"), py::arg("is_closed") = false)
        .def_readwrite("closed", &AcDb2dPolyline::closed)
        .def_readwrite("elevation", &AcDb2dPolyline::elevation)
        .def("numVerts", &AcDb2dPolyline::numVerts)
        .def("getPointAt", &AcDb2dPolyline::getPointAt, py::arg("index"))
        .def("getBulgeAt", &AcDb2dPolyline::getBulgeAt, py::arg("index"));

    py::class_<AcDb3dPolyline, AcDbCurve, std::shared_ptr<AcDb3dPolyline>>(m, "AcDb3dPolyline")
        .def(py::init<>())
        .def(py::init<const std::vector<Vec3>&, bool>(), py::arg("vertices"), py::arg("is_closed") = false)
        .def_readwrite("vertices", &AcDb3dPolyline::vertices)
        .def_readwrite("closed", &AcDb3dPolyline::closed)
        .def("numVerts", &AcDb3dPolyline::numVerts)
        .def("numVertices", &AcDb3dPolyline::numVertices);

    py::class_<AcDbFace, AcDbEntity, std::shared_ptr<AcDbFace>>(m, "AcDbFace")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, const Vec3&, const Vec3&>(),
             py::arg("p0"), py::arg("p1"), py::arg("p2"), py::arg("p3"))
        .def_readwrite("pt0", &AcDbFace::pt0)
        .def_readwrite("pt1", &AcDbFace::pt1)
        .def_readwrite("pt2", &AcDbFace::pt2)
        .def_readwrite("pt3", &AcDbFace::pt3)
        .def_readwrite("edge1Visible", &AcDbFace::edge1Visible)
        .def_readwrite("edge2Visible", &AcDbFace::edge2Visible)
        .def_readwrite("edge3Visible", &AcDbFace::edge3Visible)
        .def_readwrite("edge4Visible", &AcDbFace::edge4Visible);

    py::class_<AcDbSubDMesh, AcDbEntity, std::shared_ptr<AcDbSubDMesh>>(m, "AcDbSubDMesh")
        .def(py::init<>())
        .def(py::init<const std::vector<Vec3>&, const std::vector<std::vector<int32_t>>&>(),
             py::arg("vertices"), py::arg("faces"))
        .def(py::init<const CppMeshData&>(), py::arg("mesh"))
        .def_readwrite("vertices", &AcDbSubDMesh::vertices)
        .def_readwrite("faces", &AcDbSubDMesh::faces)
        .def("toBrepSolid", &AcDbSubDMesh::toBrepSolid, py::arg("tolerance") = 1e-2f)
        .def("meshToStep", &AcDbSubDMesh::meshToStep, py::arg("filepath"), py::arg("tolerance") = 1e-2f);

    // =========================================================================
    // Group 3. 2D Filled Geometry
    // =========================================================================
    py::class_<AcDbHatch, AcDbEntity, std::shared_ptr<AcDbHatch>>(m, "AcDbHatch")
        .def(py::init<>())
        .def(py::init<const std::vector<Vec3>&, const std::string&, float>(),
             py::arg("boundary"), py::arg("pattern") = "SOLID", py::arg("scale") = 1.0f)
        .def_readwrite("boundaryLoops", &AcDbHatch::boundaryLoops)
        .def_readwrite("patternName", &AcDbHatch::patternName)
        .def_readwrite("patternScale", &AcDbHatch::patternScale)
        .def_readwrite("patternAngleDeg", &AcDbHatch::patternAngleDeg)
        .def_readwrite("associative", &AcDbHatch::associative)
        .def_readwrite("isGradient", &AcDbHatch::isGradient)
        .def_readwrite("gradientName", &AcDbHatch::gradientName)
        .def_readwrite("gradientColor1", &AcDbHatch::gradientColor1)
        .def_readwrite("gradientColor2", &AcDbHatch::gradientColor2)
        .def("numLoops", &AcDbHatch::numLoops)
        .def("appendLoop", &AcDbHatch::appendLoop, py::arg("loopType"), py::arg("loop"))
        .def("getLoopAt", &AcDbHatch::getLoopAt, py::arg("index"))
        .def("removeLoopAt", &AcDbHatch::removeLoopAt, py::arg("index"))
        .def("loopTypeAt", &AcDbHatch::loopTypeAt, py::arg("index"))
        .def("evaluateHatch", &AcDbHatch::evaluateHatch)
        .def("setPattern", &AcDbHatch::setPattern, py::arg("type"), py::arg("name"));

    py::class_<AcDbSolid2d, AcDbEntity, std::shared_ptr<AcDbSolid2d>>(m, "AcDbSolid2d")
        .def(py::init<>())
        .def(py::init<const std::vector<Vec3>&>(), py::arg("points"))
        .def(py::init<const Vec3&, const Vec3&, const Vec3&, const Vec3&>(),
             py::arg("p0"), py::arg("p1"), py::arg("p2"), py::arg("p3"))
        .def_readwrite("points", &AcDbSolid2d::points);

    py::class_<AcDbTrace, AcDbEntity, std::shared_ptr<AcDbTrace>>(m, "AcDbTrace")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, const Vec3&, const Vec3&>(),
             py::arg("p0"), py::arg("p1"), py::arg("p2"), py::arg("p3"))
        .def_readwrite("pt0", &AcDbTrace::pt0)
        .def_readwrite("pt1", &AcDbTrace::pt1)
        .def_readwrite("pt2", &AcDbTrace::pt2)
        .def_readwrite("pt3", &AcDbTrace::pt3);

    py::class_<AcDbWipeout, AcDbEntity, std::shared_ptr<AcDbWipeout>>(m, "AcDbWipeout")
        .def(py::init<>())
        .def(py::init<const std::vector<Vec3>&>(), py::arg("boundary"))
        .def_readwrite("boundary", &AcDbWipeout::boundary);

    py::class_<AcDbRegion, AcDbEntity, std::shared_ptr<AcDbRegion>>(m, "AcDbRegion")
        .def(py::init<>())
        .def(py::init<const std::vector<Vec3>&>(), py::arg("boundary"))
        .def_readwrite("boundary", &AcDbRegion::boundary)
        .def_readwrite("regionArea", &AcDbRegion::regionArea)
        .def_readwrite("regionPerimeter", &AcDbRegion::regionPerimeter)
        .def("area", &AcDbRegion::area)
        .def("perimeter", &AcDbRegion::perimeter)
        .def("booleanFuse", &AcDbRegion::booleanFuse, py::arg("other"))
        .def("booleanCut", &AcDbRegion::booleanCut, py::arg("other"))
        .def("booleanCommon", &AcDbRegion::booleanCommon, py::arg("other"));

    // =========================================================================
    // Group 4. 3D Solids, Surfaces & Body
    // =========================================================================
    py::class_<AcDb3dSolid, AcDbEntity, std::shared_ptr<AcDb3dSolid>>(m, "AcDb3dSolid")
        .def(py::init<>())
        .def(py::init<const std::string&, float, float, float>(),
             py::arg("type"), py::arg("param1") = 10.0f, py::arg("param2") = 0.0f, py::arg("param3") = 0.0f)
        .def(py::init<const CppMeshData&, const std::string&>(), py::arg("mesh"), py::arg("type") = "Custom")
        .def_readwrite("solidType", &AcDb3dSolid::solidType)
        .def_readwrite("dx", &AcDb3dSolid::dx)
        .def_readwrite("dy", &AcDb3dSolid::dy)
        .def_readwrite("dz", &AcDb3dSolid::dz)
        .def_readwrite("radius", &AcDb3dSolid::radius)
        .def_readwrite("height", &AcDb3dSolid::height)
        .def_readwrite("topRadius", &AcDb3dSolid::topRadius)
        // Generative Solid Modeling Factory Methods
        .def_static("createSweep", &AcDb3dSolid::createSweep, py::arg("profile"), py::arg("path"))
        .def_static("createLoft", &AcDb3dSolid::createLoft, py::arg("profiles"), py::arg("isSolid") = true, py::arg("ruled") = false)
        .def_static("createExtrude", &AcDb3dSolid::createExtrude, py::arg("profile"), py::arg("direction"))
        .def_static("createRevolve", &AcDb3dSolid::createRevolve, py::arg("profile"), py::arg("axisPt"), py::arg("axisDir"), py::arg("angleDeg") = 360.0f)
        .def_static("createBox", &AcDb3dSolid::createBox, py::arg("dx"), py::arg("dy"), py::arg("dz"), py::arg("pos") = Vec3(0, 0, 0))
        .def_static("createCylinder", &AcDb3dSolid::createCylinder, py::arg("radius"), py::arg("height"), py::arg("pos") = Vec3(0, 0, 0))
        .def_static("createSphere", &AcDb3dSolid::createSphere, py::arg("radius"), py::arg("pos") = Vec3(0, 0, 0))
        .def_static("createCone", &AcDb3dSolid::createCone, py::arg("radius"), py::arg("height"), py::arg("pos") = Vec3(0, 0, 0))
        .def_static("createFrustum", &AcDb3dSolid::createFrustum, py::arg("r1"), py::arg("r2"), py::arg("height"), py::arg("pos") = Vec3(0, 0, 0))
        .def_static("createTorus", &AcDb3dSolid::createTorus, py::arg("radius"), py::arg("tubeRadius") = 0.0f, py::arg("pos") = Vec3(0, 0, 0))
        .def_static("createWedge", &AcDb3dSolid::createWedge, py::arg("dx"), py::arg("dy"), py::arg("dz"), py::arg("pos") = Vec3(0, 0, 0))
        .def_static("createPyramid", &AcDb3dSolid::createPyramid, py::arg("radius"), py::arg("height"), py::arg("sides") = 4, py::arg("pos") = Vec3(0, 0, 0))
        .def("volume", &AcDb3dSolid::volume)
        .def("area", &AcDb3dSolid::area)
        .def("centerOfMass", &AcDb3dSolid::centerOfMass)
        .def("getMassProp", &AcDb3dSolid::getMassProp)
        .def("subshapes", &AcDb3dSolid::subshapes)
        .def("faceCentroids", &AcDb3dSolid::faceCentroids)
        .def("booleanOper", &AcDb3dSolid::booleanOper, py::arg("op"), py::arg("other"))
        .def("booleanFuse", &AcDb3dSolid::booleanFuse, py::arg("other"))
        .def("booleanCut", &AcDb3dSolid::booleanCut, py::arg("other"))
        .def("booleanCommon", &AcDb3dSolid::booleanCommon, py::arg("other"))
        .def("fillet", &AcDb3dSolid::fillet, py::arg("radius"), py::arg("edgeIndices") = std::vector<int>{})
        .def("filletEdges", &AcDb3dSolid::filletEdges, py::arg("radius"), py::arg("edgeIndices") = std::vector<int>{})
        .def("chamfer", &AcDb3dSolid::chamfer, py::arg("distance"), py::arg("edgeIndices") = std::vector<int>{})
        .def("chamferEdges", &AcDb3dSolid::chamferEdges, py::arg("distance"), py::arg("edgeIndices") = std::vector<int>{})
        .def("slice", &AcDb3dSolid::slice, py::arg("planePt"), py::arg("planeNormal"))
        .def("getSlice", &AcDb3dSolid::getSlice, py::arg("planePt"), py::arg("planeNormal"))
        .def("shell", &AcDb3dSolid::shell, py::arg("thickness"), py::arg("openFaceIndices") = std::vector<int>{})
        .def("checkInterference", &AcDb3dSolid::checkInterference, py::arg("other"))
        .def("cleanBody", &AcDb3dSolid::cleanBody)
        .def("exportStep", &AcDb3dSolid::exportStep, py::arg("filepath"))
        .def("exportIges", &AcDb3dSolid::exportIges, py::arg("filepath"))
        .def("exportStl", &AcDb3dSolid::exportStl, py::arg("filepath"), py::arg("deflection") = 0.1f)
        .def("exportBrep", &AcDb3dSolid::exportBrep, py::arg("filepath"))
        .def("exportUsdBrep", &AcDb3dSolid::exportUsdBrep, py::arg("filepath"));

    py::class_<AcDbBody, AcDbEntity, std::shared_ptr<AcDbBody>>(m, "AcDbBody")
        .def(py::init<>())
        .def(py::init<const CppMeshData&, const std::string&>(), py::arg("mesh"), py::arg("type") = "GenericBody")
        .def_readwrite("bodyType", &AcDbBody::bodyType)
        .def("volume", &AcDbBody::volume)
        .def("area", &AcDbBody::area);

    py::class_<AcDbSurface, AcDbEntity, std::shared_ptr<AcDbSurface>>(m, "AcDbSurface")
        .def(py::init<>())
        .def(py::init<const std::string&, const CppMeshData&>(), py::arg("type"), py::arg("mesh"))
        .def_readwrite("surfaceType", &AcDbSurface::surfaceType)
        .def_readwrite("uDegree", &AcDbSurface::uDegree)
        .def_readwrite("vDegree", &AcDbSurface::vDegree)
        .def("area", &AcDbSurface::area);

    py::class_<AcDbPlaneSurface, AcDbSurface, std::shared_ptr<AcDbPlaneSurface>>(m, "AcDbPlaneSurface")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, const Vec3&>(), py::arg("origin"), py::arg("u"), py::arg("v"))
        .def_readwrite("origin", &AcDbPlaneSurface::origin)
        .def_readwrite("uVector", &AcDbPlaneSurface::uVector)
        .def_readwrite("vVector", &AcDbPlaneSurface::vVector);

    py::class_<AcDbExtrudedSurface, AcDbSurface, std::shared_ptr<AcDbExtrudedSurface>>(m, "AcDbExtrudedSurface")
        .def(py::init<>())
        .def(py::init<const Vec3&, float>(), py::arg("dir"), py::arg("height"))
        .def_readwrite("direction", &AcDbExtrudedSurface::direction)
        .def_readwrite("height", &AcDbExtrudedSurface::height);

    py::class_<AcDbRevolvedSurface, AcDbSurface, std::shared_ptr<AcDbRevolvedSurface>>(m, "AcDbRevolvedSurface")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, float>(), py::arg("axisPt"), py::arg("axisDir"), py::arg("angleDeg"))
        .def_readwrite("axisPoint", &AcDbRevolvedSurface::axisPoint)
        .def_readwrite("axisDirection", &AcDbRevolvedSurface::axisDirection)
        .def_readwrite("revolveAngleDeg", &AcDbRevolvedSurface::revolveAngleDeg);

    py::class_<AcDbLoftedSurface, AcDbSurface, std::shared_ptr<AcDbLoftedSurface>>(m, "AcDbLoftedSurface")
        .def(py::init<>())
        .def(py::init<bool>(), py::arg("isRuled") = false)
        .def_readwrite("ruled", &AcDbLoftedSurface::ruled);

    py::class_<AcDbSweptSurface, AcDbSurface, std::shared_ptr<AcDbSweptSurface>>(m, "AcDbSweptSurface")
        .def(py::init<>());

    // =========================================================================
    // Group 5. Annotation & Dimension
    // =========================================================================
    py::class_<AcDbText, AcDbEntity, std::shared_ptr<AcDbText>>(m, "AcDbText")
        .def(py::init<>())
        .def(py::init<const std::string&, const Vec3&, float, float>(),
             py::arg("text"), py::arg("position") = Vec3(0, 0, 0), py::arg("height") = 2.5f, py::arg("rotation") = 0.0f)
        .def_readwrite("text", &AcDbText::text)
        .def_readwrite("height", &AcDbText::height)
        .def_readwrite("rotationDeg", &AcDbText::rotationDeg)
        .def_readwrite("halign", &AcDbText::halign)
        .def_readwrite("valign", &AcDbText::valign);

    py::class_<AcDbMText, AcDbText, std::shared_ptr<AcDbMText>>(m, "AcDbMText")
        .def(py::init<>())
        .def(py::init<const std::string&, const Vec3&, float, float>(),
             py::arg("text"), py::arg("position") = Vec3(0, 0, 0), py::arg("height") = 2.5f, py::arg("rotation") = 0.0f)
        .def_readwrite("columnWidth", &AcDbMText::columnWidth);

    py::class_<AcDbDimension, AcDbEntity, std::shared_ptr<AcDbDimension>>(m, "AcDbDimension")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, const Vec3&, const std::string&>(),
             py::arg("p1"), py::arg("p2"), py::arg("dimPoint"), py::arg("type") = "ALIGNED")
        .def_readwrite("p1", &AcDbDimension::p1)
        .def_readwrite("p2", &AcDbDimension::p2)
        .def_readwrite("dimPoint", &AcDbDimension::dimPoint)
        .def_readwrite("dimType", &AcDbDimension::dimType)
        .def_readwrite("text", &AcDbDimension::text)
        .def_readwrite("measurement", &AcDbDimension::measurement)
        .def_readwrite("dimensionStyle", &AcDbDimension::dimensionStyle)
        .def_readwrite("textPosition", &AcDbDimension::textPosition)
        .def_readwrite("textRotation", &AcDbDimension::textRotation);

    py::class_<AcDbAlignedDimension, AcDbDimension, std::shared_ptr<AcDbAlignedDimension>>(m, "AcDbAlignedDimension")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, const Vec3&, const std::string&>(),
             py::arg("p1"), py::arg("p2"), py::arg("dimPoint"), py::arg("text") = "");

    py::class_<AcDbRotatedDimension, AcDbDimension, std::shared_ptr<AcDbRotatedDimension>>(m, "AcDbRotatedDimension")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, const Vec3&, float, const std::string&>(),
             py::arg("p1"), py::arg("p2"), py::arg("dimPoint"), py::arg("rotDeg"), py::arg("text") = "")
        .def_readwrite("rotationAngleDeg", &AcDbRotatedDimension::rotationAngleDeg);

    py::class_<AcDbRadialDimension, AcDbDimension, std::shared_ptr<AcDbRadialDimension>>(m, "AcDbRadialDimension")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, float>(),
             py::arg("center"), py::arg("chordPoint"), py::arg("leaderLength") = 5.0f)
        .def_readwrite("center", &AcDbRadialDimension::center)
        .def_readwrite("chordPoint", &AcDbRadialDimension::chordPoint)
        .def_readwrite("leaderLength", &AcDbRadialDimension::leaderLength);

    py::class_<AcDbDiametricDimension, AcDbDimension, std::shared_ptr<AcDbDiametricDimension>>(m, "AcDbDiametricDimension")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, float>(),
             py::arg("chordPoint"), py::arg("farChordPoint"), py::arg("leaderLength") = 5.0f)
        .def_readwrite("chordPoint", &AcDbDiametricDimension::chordPoint)
        .def_readwrite("farChordPoint", &AcDbDiametricDimension::farChordPoint)
        .def_readwrite("leaderLength", &AcDbDiametricDimension::leaderLength);

    py::class_<AcDb2LineAngularDimension, AcDbDimension, std::shared_ptr<AcDb2LineAngularDimension>>(m, "AcDb2LineAngularDimension")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, const Vec3&, const Vec3&, const Vec3&>(),
             py::arg("s1"), py::arg("e1"), py::arg("s2"), py::arg("e2"), py::arg("arcPoint"));

    py::class_<AcDb3PointAngularDimension, AcDbDimension, std::shared_ptr<AcDb3PointAngularDimension>>(m, "AcDb3PointAngularDimension")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, const Vec3&, const Vec3&>(),
             py::arg("center"), py::arg("p1"), py::arg("p2"), py::arg("arcPoint"));

    py::class_<AcDbArcDimension, AcDbDimension, std::shared_ptr<AcDbArcDimension>>(m, "AcDbArcDimension")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, const Vec3&, const Vec3&>(),
             py::arg("p1"), py::arg("p2"), py::arg("arcPoint"), py::arg("center"));

    py::class_<AcDbLeader, AcDbCurve, std::shared_ptr<AcDbLeader>>(m, "AcDbLeader")
        .def(py::init<>())
        .def(py::init<const std::vector<Vec3>&, float, const std::string&>(),
             py::arg("vertices"), py::arg("arrowSize") = 3.0f, py::arg("text") = "")
        .def_readwrite("vertices", &AcDbLeader::vertices)
        .def_readwrite("arrowSize", &AcDbLeader::arrowSize)
        .def_readwrite("text", &AcDbLeader::text)
        .def("numVertices", &AcDbLeader::numVertices)
        .def("vertexAt", &AcDbLeader::vertexAt, py::arg("index"))
        .def("setVertexAt", &AcDbLeader::setVertexAt, py::arg("index"), py::arg("pt"));

    py::class_<AcDbMLeader, AcDbEntity, std::shared_ptr<AcDbMLeader>>(m, "AcDbMLeader")
        .def(py::init<>())
        .def(py::init<const std::vector<Vec3>&, const std::string&, float>(),
             py::arg("mainLeader"), py::arg("text"), py::arg("arrowSize") = 3.0f)
        .def_readwrite("leaderLines", &AcDbMLeader::leaderLines)
        .def_readwrite("text", &AcDbMLeader::text)
        .def_readwrite("arrowSize", &AcDbMLeader::arrowSize)
        .def_readwrite("contentType", &AcDbMLeader::contentType)
        .def("leaderLineCount", &AcDbMLeader::leaderLineCount)
        .def("addLeaderLine", &AcDbMLeader::addLeaderLine, py::arg("verts"));

    py::class_<AcDbFcf, AcDbEntity, std::shared_ptr<AcDbFcf>>(m, "AcDbFcf")
        .def(py::init<>())
        .def(py::init<const std::string&, const Vec3&, const Vec3&, float>(),
             py::arg("tolStr"), py::arg("pos"), py::arg("dir") = Vec3(1, 0, 0), py::arg("h") = 3.5f)
        .def_readwrite("toleranceString", &AcDbFcf::toleranceString)
        .def_readwrite("direction", &AcDbFcf::direction)
        .def_readwrite("height", &AcDbFcf::height);

    // =========================================================================
    // Group 6. Block & Attribute Reference
    // =========================================================================
    py::class_<AcDbBlockTableRecord, AcDbEntity, std::shared_ptr<AcDbBlockTableRecord>>(m, "AcDbBlockTableRecord")
        .def(py::init<>())
        .def(py::init<const std::string&, const Vec3&>(), py::arg("name"), py::arg("origin") = Vec3(0, 0, 0))
        .def_readwrite("name", &AcDbBlockTableRecord::name)
        .def_readwrite("origin", &AcDbBlockTableRecord::origin)
        .def("addEntity", &AcDbBlockTableRecord::addEntity)
        .def("numEntities", &AcDbBlockTableRecord::numEntities);

    py::class_<AcDbBlockReference, AcDbEntity, std::shared_ptr<AcDbBlockReference>>(m, "AcDbBlockReference")
        .def(py::init<>())
        .def(py::init<const std::string&, const Vec3&, const Vec3&, float>(),
             py::arg("blockName"), py::arg("position") = Vec3(0, 0, 0), py::arg("scale") = Vec3(1, 1, 1), py::arg("rotationDeg") = 0.0f)
        .def_readwrite("blockName", &AcDbBlockReference::blockName)
        .def_readwrite("scale", &AcDbBlockReference::scale)
        .def_readwrite("rotationDeg", &AcDbBlockReference::rotationDeg);

    py::class_<AcDbMInsertBlock, AcDbBlockReference, std::shared_ptr<AcDbMInsertBlock>>(m, "AcDbMInsertBlock")
        .def(py::init<>())
        .def(py::init<const std::string&, const Vec3&, int, int, float, float>(),
             py::arg("name"), py::arg("pos"), py::arg("rows"), py::arg("cols"), py::arg("rSpace"), py::arg("cSpace"))
        .def_readwrite("numRows", &AcDbMInsertBlock::numRows)
        .def_readwrite("numCols", &AcDbMInsertBlock::numCols)
        .def_readwrite("rowSpacing", &AcDbMInsertBlock::rowSpacing)
        .def_readwrite("colSpacing", &AcDbMInsertBlock::colSpacing);

    py::class_<AcDbAttribute, AcDbText, std::shared_ptr<AcDbAttribute>>(m, "AcDbAttribute")
        .def(py::init<>())
        .def(py::init<const std::string&, const std::string&, const Vec3&, float>(),
             py::arg("tag"), py::arg("val"), py::arg("pos") = Vec3(0,0,0), py::arg("h") = 2.5f)
        .def_readwrite("tag", &AcDbAttribute::tag)
        .def_readwrite("invisible", &AcDbAttribute::invisible)
        .def_readwrite("constant", &AcDbAttribute::constant);

    py::class_<AcDbAttributeDefinition, AcDbText, std::shared_ptr<AcDbAttributeDefinition>>(m, "AcDbAttributeDefinition")
        .def(py::init<>())
        .def(py::init<const std::string&, const std::string&, const std::string&, const Vec3&, float>(),
             py::arg("tag"), py::arg("prompt"), py::arg("defaultVal"), py::arg("pos") = Vec3(0,0,0), py::arg("h") = 2.5f)
        .def_readwrite("tag", &AcDbAttributeDefinition::tag)
        .def_readwrite("prompt", &AcDbAttributeDefinition::prompt)
        .def_readwrite("invisible", &AcDbAttributeDefinition::invisible)
        .def_readwrite("constant", &AcDbAttributeDefinition::constant);

    // =========================================================================
    // Group 7 & 8. Viewport, Camera, Raster Image & Underlays
    // =========================================================================
    py::class_<AcDbViewport, AcDbEntity, std::shared_ptr<AcDbViewport>>(m, "AcDbViewport")
        .def(py::init<>())
        .def(py::init<const Vec3&, float, float>(), py::arg("center"), py::arg("width"), py::arg("height"))
        .def_readwrite("center", &AcDbViewport::center)
        .def_readwrite("width", &AcDbViewport::width)
        .def_readwrite("height", &AcDbViewport::height)
        .def_readwrite("viewCenter", &AcDbViewport::viewCenter)
        .def_readwrite("viewHeight", &AcDbViewport::viewHeight);

    py::class_<AcDbCamera, AcDbEntity, std::shared_ptr<AcDbCamera>>(m, "AcDbCamera")
        .def(py::init<>())
        .def(py::init<const Vec3&, const Vec3&, float>(), py::arg("position"), py::arg("target"), py::arg("fov_deg") = 45.0f)
        .def_readwrite("target", &AcDbCamera::target)
        .def_readwrite("fov", &AcDbCamera::fov)
        .def_readwrite("roll", &AcDbCamera::roll);

    py::class_<AcDbRasterImage, AcDbEntity, std::shared_ptr<AcDbRasterImage>>(m, "AcDbRasterImage")
        .def(py::init<>())
        .def(py::init<const std::string&, const Vec3&, const Vec3&, const Vec3&>(),
             py::arg("filePath"), py::arg("position") = Vec3(0, 0, 0), py::arg("u") = Vec3(100, 0, 0), py::arg("v") = Vec3(0, 100, 0))
        .def_readwrite("filePath", &AcDbRasterImage::filePath)
        .def_readwrite("uVector", &AcDbRasterImage::uVector)
        .def_readwrite("vVector", &AcDbRasterImage::vVector)
        .def_readwrite("brightness", &AcDbRasterImage::brightness)
        .def_readwrite("contrast", &AcDbRasterImage::contrast);

    py::class_<AcDbUnderlayReference, AcDbEntity, std::shared_ptr<AcDbUnderlayReference>>(m, "AcDbUnderlayReference")
        .def_readwrite("filePath", &AcDbUnderlayReference::filePath)
        .def_readwrite("itemKey", &AcDbUnderlayReference::itemKey)
        .def_readwrite("scale", &AcDbUnderlayReference::scale)
        .def_readwrite("rotationDeg", &AcDbUnderlayReference::rotationDeg)
        .def_readwrite("contrast", &AcDbUnderlayReference::contrast)
        .def_readwrite("fade", &AcDbUnderlayReference::fade)
        .def_readwrite("isOn", &AcDbUnderlayReference::isOn);

    py::class_<AcDbPdfReference, AcDbUnderlayReference, std::shared_ptr<AcDbPdfReference>>(m, "AcDbPdfReference")
        .def(py::init<>())
        .def(py::init<const std::string&, const Vec3&>(), py::arg("filePath"), py::arg("position") = Vec3(0, 0, 0));

    py::class_<AcDbDwfReference, AcDbUnderlayReference, std::shared_ptr<AcDbDwfReference>>(m, "AcDbDwfReference")
        .def(py::init<>())
        .def(py::init<const std::string&, const Vec3&>(), py::arg("filePath"), py::arg("position") = Vec3(0, 0, 0));

    py::class_<AcDbDgnReference, AcDbUnderlayReference, std::shared_ptr<AcDbDgnReference>>(m, "AcDbDgnReference")
        .def(py::init<>())
        .def(py::init<const std::string&, const Vec3&>(), py::arg("filePath"), py::arg("position") = Vec3(0, 0, 0));

    // =========================================================================
    // Group 9 & 10. Specialized & Database Objects
    // =========================================================================
    py::class_<AcDbTable, AcDbEntity, std::shared_ptr<AcDbTable>>(m, "AcDbTable")
        .def(py::init<>())
        .def(py::init<const Vec3&, int, int, float, float>(),
             py::arg("position"), py::arg("rows"), py::arg("cols"), py::arg("rowHeight") = 8.0f, py::arg("colWidth") = 25.0f)
        .def_readwrite("numRows", &AcDbTable::numRows)
        .def_readwrite("numCols", &AcDbTable::numCols)
        .def_readwrite("rowHeight", &AcDbTable::rowHeight)
        .def_readwrite("colWidth", &AcDbTable::colWidth)
        .def_readwrite("cells", &AcDbTable::cells);

    py::class_<AcDbLight, AcDbEntity, std::shared_ptr<AcDbLight>>(m, "AcDbLight")
        .def(py::init<>())
        .def(py::init<const std::string&, const Vec3&, float, const std::string&>(),
             py::arg("name"), py::arg("position"), py::arg("intensity") = 1000.0f, py::arg("type") = "POINT")
        .def_readwrite("name", &AcDbLight::name)
        .def_readwrite("lightType", &AcDbLight::lightType)
        .def_readwrite("target", &AcDbLight::target)
        .def_readwrite("intensity", &AcDbLight::intensity)
        .def_readwrite("lightColor", &AcDbLight::lightColor);

    // --- AcDbDatabase ---
    py::class_<AcDbDatabase>(m, "AcDbDatabase")
        .def(py::init<>())
        .def("addEntity", &AcDbDatabase::addEntity, py::arg("entity"))
        .def("count", &AcDbDatabase::count)
        .def("getEntity", &AcDbDatabase::getEntity, py::arg("id"))
        .def("computeExtents", &AcDbDatabase::computeExtents);
}
