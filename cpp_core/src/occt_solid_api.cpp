// -*- coding: utf-8 -*-
#include "occt_solid_api.h"

#include <Bnd_Box.hxx>
#include <BRepAdaptor_Curve.hxx>
#include <BRepAdaptor_Surface.hxx>
#include <BRepAlgoAPI_Common.hxx>
#include <BRepAlgoAPI_Cut.hxx>
#include <BRepAlgoAPI_Fuse.hxx>
#include <BRepBndLib.hxx>
#include <BRepBuilderAPI_MakeEdge.hxx>
#include <BRepBuilderAPI_MakeFace.hxx>
#include <BRepBuilderAPI_MakePolygon.hxx>
#include <BRepBuilderAPI_MakeSolid.hxx>
#include <BRepBuilderAPI_MakeWire.hxx>
#include <BRepBuilderAPI_GTransform.hxx>
#include <BRepBuilderAPI_Transform.hxx>
#include <BRepBuilderAPI_Sewing.hxx>
#include <BRepCheck_Analyzer.hxx>
#include <BRepGProp.hxx>
#include <BRepLib.hxx>
#include <BRepMesh_IncrementalMesh.hxx>
#include <BRepOffsetAPI_DraftAngle.hxx>
#include <BRepPrimAPI_MakeBox.hxx>
#include <BRepPrimAPI_MakeCone.hxx>
#include <BRepPrimAPI_MakeCylinder.hxx>
#include <BRepPrimAPI_MakePrism.hxx>
#include <BRepPrimAPI_MakeRevol.hxx>
#include <BRepPrimAPI_MakeSphere.hxx>
#include <BRepPrimAPI_MakeWedge.hxx>
#include <BRep_Tool.hxx>
#include <GCPnts_UniformDeflection.hxx>
#include <GC_MakeArcOfCircle.hxx>
#include <GProp_GProps.hxx>
#include <Poly_Polygon3D.hxx>
#include <Poly_Triangulation.hxx>
#include <ShapeAnalysis_FreeBounds.hxx>
#include <ShapeUpgrade_UnifySameDomain.hxx>
#include <TopExp.hxx>
#include <TopExp_Explorer.hxx>
#include <NCollection_HSequence.hxx>
#include <NCollection_IndexedMap.hxx>
#include <TopTools_ShapeMapHasher.hxx>
#include <TopLoc_Location.hxx>
#include <TopoDS.hxx>
#include <TopoDS_Edge.hxx>
#include <TopoDS_Face.hxx>
#include <TopoDS_Shape.hxx>
#include <TopoDS_Shell.hxx>
#include <TopoDS_Solid.hxx>
#include <TopoDS_Wire.hxx>
#include <gp_Ax1.hxx>
#include <gp_Ax2.hxx>
#include <gp_Circ.hxx>
#include <gp_Dir.hxx>
#include <gp_GTrsf.hxx>
#include <gp_Pln.hxx>
#include <gp_Pnt.hxx>
#include <gp_Trsf.hxx>
#include <gp_Vec.hxx>

#include <cmath>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <vector>

namespace {

template <typename T>
T* alloc_copy(const std::vector<T>& vec) {
    if (vec.empty()) return nullptr;
    T* ptr = static_cast<T*>(std::malloc(sizeof(T) * vec.size()));
    if (ptr) {
        std::memcpy(ptr, vec.data(), sizeof(T) * vec.size());
    }
    return ptr;
}

void* wrap_shape(const TopoDS_Shape& shape) {
    if (shape.IsNull()) return nullptr;
    return new TopoDS_Shape(shape);
}

const TopoDS_Shape& shape_at(const void* ptr) {
    return *static_cast<const TopoDS_Shape*>(ptr);
}

gp_Pnt point_at(const double* coords) {
    return gp_Pnt(coords[0], coords[1], coords[2]);
}

gp_Dir direction_at(const double* coords) {
    return gp_Dir(coords[0], coords[1], coords[2]);
}

void write_point(const gp_Pnt& point, double* coords) {
    coords[0] = point.X();
    coords[1] = point.Y();
    coords[2] = point.Z();
}

void compute_aabb(const TopoDS_Shape& shape, AABB* out_aabb) {
    if (!out_aabb) return;
    Bnd_Box box;
    BRepBndLib::Add(shape, box, false);
    if (box.IsVoid()) {
        *out_aabb = AABB{};
        return;
    }
    double xmin, ymin, zmin, xmax, ymax, zmax;
    box.Get(xmin, ymin, zmin, xmax, ymax, zmax);
    out_aabb->min_pt = { static_cast<float>(xmin), static_cast<float>(ymin), static_cast<float>(zmin) };
    out_aabb->max_pt = { static_cast<float>(xmax), static_cast<float>(ymax), static_cast<float>(zmax) };
    out_aabb->center = (out_aabb->min_pt + out_aabb->max_pt) * 0.5f;
    out_aabb->size = out_aabb->max_pt - out_aabb->min_pt;
    out_aabb->radius = out_aabb->size.length() * 0.5f;
}

} // namespace

extern "C" {

CAD_API void* cad_occt_create_box(double dx, double dy, double dz) {
    try {
        BRepPrimAPI_MakeBox mk(gp_Pnt(-dx * 0.5, -dy * 0.5, -dz * 0.5), dx, dy, dz);
        return wrap_shape(mk.Shape());
    } catch (...) {
        return nullptr;
    }
}

CAD_API void* cad_occt_create_cylinder(double radius, double height) {
    try {
        double r = std::fabs(radius) > 1e-6 ? std::fabs(radius) : 1.0;
        double h = std::fabs(height) > 1e-6 ? std::fabs(height) : 1.0;
        gp_Ax2 ax(gp_Pnt(0.0, 0.0, -h * 0.5), gp_Dir(0.0, 0.0, 1.0));
        BRepPrimAPI_MakeCylinder mk(ax, r, h);
        return wrap_shape(mk.Shape());
    } catch (...) {
        return nullptr;
    }
}

CAD_API void* cad_occt_create_cone(double bottom_radius, double top_radius, double height) {
    try {
        const double r1 = bottom_radius;
        const double r2 = top_radius;
        const double h = height;
        gp_Ax2 ax(gp_Pnt(0.0, 0.0, -h * 0.5), gp_Dir(0.0, 0.0, 1.0));
        if (r1 == r2) {
            BRepPrimAPI_MakeCylinder mk(ax, std::max(r1, r2), h);
            return wrap_shape(mk.Shape());
        }
        BRepPrimAPI_MakeCone mk(ax, r1, r2, h);
        return wrap_shape(mk.Shape());
    } catch (...) {
        return nullptr;
    }
}

CAD_API void* cad_occt_create_sphere(double radius) {
    try {
        BRepPrimAPI_MakeSphere mk(radius);
        return wrap_shape(mk.Shape());
    } catch (...) {
        return nullptr;
    }
}

CAD_API void* cad_occt_create_wedge(double dx, double dy, double dz) {
    try {
        const gp_Ax2 ax(gp_Pnt(-dx * 0.5, -dy * 0.5, -dz * 0.5), gp::DZ(), gp::DX());
        BRepPrimAPI_MakeWedge mk(ax, dx, dy, dz, 0.0);
        return wrap_shape(mk.Shape());
    } catch (...) {
        return nullptr;
    }
}

CAD_API void* cad_occt_extrude_polygon(const double* pts_xy, int32_t count, double z, double height) {
    try {
        if (!pts_xy || count < 3) return nullptr;
        BRepBuilderAPI_MakePolygon poly;
        for (int32_t i = 0; i < count; ++i) {
            double x = pts_xy[i * 2];
            double y = pts_xy[i * 2 + 1];
            poly.Add(gp_Pnt(x, y, z));
        }
        poly.Close();
        if (!poly.IsDone()) return nullptr;
        TopoDS_Face face = BRepBuilderAPI_MakeFace(poly.Wire(), Standard_True);
        if (face.IsNull()) return nullptr;
        double h = std::fabs(height) > 1e-6 ? height : 1.0;
        BRepPrimAPI_MakePrism prism(face, gp_Vec(0.0, 0.0, h));
        return wrap_shape(prism.Shape());
    } catch (...) {
        return nullptr;
    }
}

CAD_API void* cad_occt_extrude_circle(double cx, double cy, double cz, double radius, double height) {
    try {
        double r = std::fabs(radius) > 1e-6 ? std::fabs(radius) : 1.0;
        gp_Ax2 ax(gp_Pnt(cx, cy, cz), gp_Dir(0.0, 0.0, 1.0));
        gp_Circ circ(ax, r);
        TopoDS_Edge edge = BRepBuilderAPI_MakeEdge(circ);
        TopoDS_Wire wire = BRepBuilderAPI_MakeWire(edge);
        TopoDS_Face face = BRepBuilderAPI_MakeFace(wire, Standard_True);
        if (face.IsNull()) return nullptr;
        double h = std::fabs(height) > 1e-6 ? height : 1.0;
        BRepPrimAPI_MakePrism prism(face, gp_Vec(0.0, 0.0, h));
        return wrap_shape(prism.Shape());
    } catch (...) {
        return nullptr;
    }
}

CAD_API void* cad_occt_revolve_polygon(const double* pts_xy, int32_t count, double z, const double* axis_pt, const double* axis_dir, double angle_rad) {
    try {
        if (!pts_xy || count < 3 || !axis_pt || !axis_dir) return nullptr;
        BRepBuilderAPI_MakePolygon poly;
        for (int32_t i = 0; i < count; ++i) {
            poly.Add(gp_Pnt(pts_xy[i * 2], pts_xy[i * 2 + 1], z));
        }
        poly.Close();
        if (!poly.IsDone()) return nullptr;
        TopoDS_Face face = BRepBuilderAPI_MakeFace(poly.Wire(), Standard_True);
        if (face.IsNull()) return nullptr;
        gp_Ax1 ax(gp_Pnt(axis_pt[0], axis_pt[1], axis_pt[2]), gp_Dir(axis_dir[0], axis_dir[1], axis_dir[2]));
        BRepPrimAPI_MakeRevol revol(face, ax, angle_rad);
        return wrap_shape(revol.Shape());
    } catch (...) {
        return nullptr;
    }
}

CAD_API void* cad_occt_boolean(void* shape_a, void* shape_b, int32_t op) {
    try {
        if (!shape_a || !shape_b) return nullptr;
        const TopoDS_Shape& a = *static_cast<TopoDS_Shape*>(shape_a);
        const TopoDS_Shape& b = *static_cast<TopoDS_Shape*>(shape_b);
        if (a.IsNull() || b.IsNull()) return nullptr;

        TopoDS_Shape res;
        if (op == 0) {
            BRepAlgoAPI_Fuse algo(a, b);
            algo.Build();
            if (!algo.IsDone()) return nullptr;
            res = algo.Shape();
        } else if (op == 1) {
            BRepAlgoAPI_Cut algo(a, b);
            algo.Build();
            if (!algo.IsDone()) return nullptr;
            res = algo.Shape();
        } else {
            BRepAlgoAPI_Common algo(a, b);
            algo.Build();
            if (!algo.IsDone()) return nullptr;
            res = algo.Shape();
        }
        return wrap_shape(res);
    } catch (...) {
        return nullptr;
    }
}

CAD_API void* cad_occt_transform(void* shape, const double* m) {
    try {
        if (!shape || !m) return nullptr;
        const TopoDS_Shape& s = *static_cast<TopoDS_Shape*>(shape);
        if (s.IsNull()) return nullptr;

        const gp_Vec x(m[0], m[4], m[8]);
        const gp_Vec y(m[1], m[5], m[9]);
        const gp_Vec z(m[2], m[6], m[10]);
        const double scale = x.SquareMagnitude();
        const double tol = scale * 1e-12;
        if (std::abs(scale - y.SquareMagnitude()) > tol ||
            std::abs(scale - z.SquareMagnitude()) > tol ||
            std::abs(x.Dot(y)) > tol || std::abs(x.Dot(z)) > tol || std::abs(y.Dot(z)) > tol) {
            const gp_Mat linear(x.XYZ(), y.XYZ(), z.XYZ());
            BRepBuilderAPI_GTransform xform(s, gp_GTrsf(linear, gp_XYZ(m[3], m[7], m[11])), true);
            return wrap_shape(xform.Shape());
        }
        gp_Trsf trsf;
        trsf.SetValues(
            m[0], m[1], m[2], m[3],
            m[4], m[5], m[6], m[7],
            m[8], m[9], m[10], m[11]
        );
        BRepBuilderAPI_Transform xform(s, trsf, Standard_True);
        return wrap_shape(xform.Shape());
    } catch (...) {
        return nullptr;
    }
}

CAD_API int32_t cad_occt_make_regions(const double* records, int32_t count, void*** regions) {
    *regions = nullptr;
    try {
        if (count == 0) return 0;
        auto edges = occ::handle<NCollection_HSequence<TopoDS_Shape>>(new NCollection_HSequence<TopoDS_Shape>());
        for (int32_t i = 0; i < count; ++i) {
            const double* r = records + i * 12;
            const gp_Pnt start = point_at(r + 1);
            if (r[0] == 0) {
                edges->Append(BRepBuilderAPI_MakeEdge(start, point_at(r + 4)).Edge());
            } else if (r[0] == 1) {
                const auto arc = GC_MakeArcOfCircle(start, point_at(r + 7), point_at(r + 4)).Value();
                edges->Append(BRepBuilderAPI_MakeEdge(arc).Edge());
            } else {
                const gp_Circ circle(gp_Ax2(start, direction_at(r + 4)), r[7]);
                edges->Append(BRepBuilderAPI_MakeEdge(circle).Edge());
            }
        }
        const auto wires = ShapeAnalysis_FreeBounds::ConnectEdgesToWires(edges, 1e-7, false);
        std::vector<std::unique_ptr<TopoDS_Shape>> owned;
        std::vector<void*> handles;
        for (int i = 1; i <= wires->Length(); ++i) {
            const auto wire = TopoDS::Wire(wires->Value(i));
            if (!BRep_Tool::IsClosed(wire)) continue;
            BRepBuilderAPI_MakeFace builder(wire, true);
            if (!builder.IsDone() || !BRepCheck_Analyzer(builder.Face()).IsValid()) return -1;
            owned.push_back(std::make_unique<TopoDS_Shape>(builder.Face()));
            handles.push_back(owned.back().get());
        }
        if (handles.empty()) return 0;
        *regions = alloc_copy(handles);
        if (!*regions) return -1;
        for (auto& face : owned) face.release();
        return static_cast<int32_t>(handles.size());
    } catch (...) {
        return -1;
    }
}

CAD_API void* cad_occt_extrude_region(void* shape, const double* direction, double taper) {
    try {
        const auto& profile = shape_at(shape);
        const gp_Vec vector(direction[0], direction[1], direction[2]);
        BRepPrimAPI_MakePrism prism(profile, vector);
        if (taper == 0.0) return wrap_shape(prism.Shape());

        const gp_Dir pull(vector);
        BRepOffsetAPI_DraftAngle draft(prism.Shape());
        for (TopExp_Explorer faces(profile, TopAbs_FACE); faces.More(); faces.Next()) {
            const auto face = TopoDS::Face(faces.Current());
            const auto plane = BRepAdaptor_Surface(face).Plane();
            for (TopExp_Explorer edges(face, TopAbs_EDGE); edges.More(); edges.Next()) {
                const auto& generated = prism.Generated(edges.Current());
                for (const auto& side : generated) {
                    if (side.ShapeType() != TopAbs_FACE) continue;
                    const auto sideFace = TopoDS::Face(side);
                    const auto& modified = draft.ModifiedFaces();
                    if (std::any_of(modified.begin(), modified.end(), [&](const TopoDS_Shape& f) {
                            return f.IsSame(sideFace);
                        })) continue;
                    draft.Add(sideFace, pull, taper, plane);
                    if (!draft.AddDone()) return nullptr;
                }
            }
        }
        draft.Build();
        if (!draft.IsDone() || !BRepCheck_Analyzer(draft.Shape()).IsValid()) return nullptr;
        return wrap_shape(draft.Shape());
    } catch (...) {
        return nullptr;
    }
}

CAD_API void* cad_occt_revolve_region(void* shape, const double* origin, const double* axis, double angle) {
    try {
        gp_Dir direction = direction_at(axis);
        if (angle < 0.0) direction.Reverse();
        BRepPrimAPI_MakeRevol revolve(shape_at(shape), gp_Ax1(point_at(origin), direction), std::abs(angle));
        return wrap_shape(revolve.Shape());
    } catch (...) {
        return nullptr;
    }
}

CAD_API void* cad_occt_solid_from_mesh(const double* vertices, int32_t vertex_count,
                                      const int32_t* faces, int32_t face_size, int32_t optimize) {
    try {
        if (!vertices || !faces || vertex_count < 4 || face_size < 4) return nullptr;
        BRepBuilderAPI_Sewing sew(1e-7);
        for (int32_t i = 0; i < face_size;) {
            const int32_t count = faces[i++];
            if (count < 3 || count > face_size - i) return nullptr;
            BRepBuilderAPI_MakePolygon polygon;
            for (int32_t j = 0; j < count; ++j) {
                const int32_t index = faces[i++];
                if (index < 0 || index >= vertex_count) return nullptr;
                polygon.Add(point_at(vertices + 3LL * index));
            }
            polygon.Close();
            if (!polygon.IsDone()) return nullptr;
            BRepBuilderAPI_MakeFace face(polygon.Wire(), true);
            if (!face.IsDone()) return nullptr;
            sew.Add(face.Face());
        }
        sew.Perform();
        const TopoDS_Shape& shell = sew.SewedShape();
        if (shell.IsNull() || shell.ShapeType() != TopAbs_SHELL || !BRep_Tool::IsClosed(shell))
            return nullptr;
        TopoDS_Solid solid = BRepBuilderAPI_MakeSolid(TopoDS::Shell(shell)).Solid();
        if (!BRepLib::OrientClosedSolid(solid) || !BRepCheck_Analyzer(solid).IsValid())
            return nullptr;
        if (!optimize) return wrap_shape(solid);
        ShapeUpgrade_UnifySameDomain unify(solid, true, true);
        unify.Build();
        return wrap_shape(unify.Shape());
    } catch (...) {
        return nullptr;
    }
}

CAD_API int32_t cad_occt_clip(void* shape, const double* origin, const double* normal, int32_t mode, void** result) {
    *result = nullptr;
    try {
        const auto& input = shape_at(shape);
        if (!TopExp_Explorer(input, TopAbs_SOLID).More()) return 1;
        Bnd_Box box;
        BRepBndLib::AddOptimal(input, box, false, false);
        auto point = point_at(origin);
        auto direction = direction_at(normal);
        if (mode < 0) direction.Reverse();
        const gp_Pnt center((box.CornerMin().XYZ() + box.CornerMax().XYZ()) / 2.0);
        point.Translate(gp_Vec(point, center) - gp_Vec(direction) * gp_Vec(point, center).Dot(gp_Vec(direction)));
        const double size = box.CornerMin().Distance(box.CornerMax()) + center.Distance(point) + 1.0;
        const TopoDS_Face plane = BRepBuilderAPI_MakeFace(gp_Pln(point, direction), -size, size, -size, size).Face();
        TopoDS_Shape tool = plane;
        if (mode != 0) tool = BRepPrimAPI_MakePrism(plane, gp_Vec(direction) * size).Shape();
        BRepAlgoAPI_Common common(input, tool);
        if (!common.IsDone() || common.HasErrors()) return 0;
        if (TopExp_Explorer(common.Shape(), mode == 0 ? TopAbs_FACE : TopAbs_SOLID).More())
            *result = wrap_shape(common.Shape());
        return 1;
    } catch (...) {
        return 0;
    }
}

CAD_API int32_t cad_occt_properties(void* shape, int32_t surface, double* values) {
    try {
        const auto& input = shape_at(shape);
        if (!TopExp_Explorer(input, surface ? TopAbs_FACE : TopAbs_SOLID).More()) return 2;
        GProp_GProps properties;
        if (surface) BRepGProp::SurfaceProperties(input, properties);
        else BRepGProp::VolumeProperties(input, properties);
        Bnd_Box bounds;
        BRepBndLib::AddOptimal(input, bounds, false, false);
        values[0] = std::abs(properties.Mass());
        write_point(properties.CentreOfMass(), values + 1);
        write_point(bounds.CornerMin(), values + 4);
        write_point(bounds.CornerMax(), values + 7);
        if (surface) {
            const TopExp_Explorer faces(input, TopAbs_FACE);
            const BRepAdaptor_Surface face(TopoDS::Face(faces.Current()));
            if (face.GetType() == GeomAbs_Plane) {
                const gp_Dir normal = face.Plane().Axis().Direction();
                values[10] = normal.X();
                values[11] = normal.Y();
                values[12] = normal.Z();
            }
        }
        return 1;
    } catch (...) {
        return 0;
    }
}

CAD_API int32_t cad_occt_region_edges(void* shape, double** records) {
    *records = nullptr;
    try {
        NCollection_IndexedMap<TopoDS_Shape, TopTools_ShapeMapHasher> edges;
        TopExp::MapShapes(shape_at(shape), TopAbs_EDGE, edges);
        std::vector<double> data;
        for (int index = 1; index <= edges.Extent(); ++index) {
            const auto edge = TopoDS::Edge(edges(index));
            if (BRep_Tool::Degenerated(edge)) continue;
            const BRepAdaptor_Curve curve(edge);
            const double first = curve.FirstParameter();
            const double last = curve.LastParameter();
            if (curve.GetType() == GeomAbs_Circle) {
                const auto circle = curve.Circle();
                double row[16]{};
                row[0] = last - first >= 2.0 * std::acos(-1.0) - 1e-8 ? 2 : 1;
                write_point(curve.Value(first), row + 1);
                write_point(curve.Value(last), row + 4);
                write_point(circle.Location(), row + 7);
                const gp_Dir normal = circle.Axis().Direction();
                row[10] = normal.X();
                row[11] = normal.Y();
                row[12] = normal.Z();
                row[13] = circle.Radius();
                row[14] = last - first;
                data.insert(data.end(), row, row + 16);
                continue;
            }
            auto append_line = [&](const gp_Pnt& start, const gp_Pnt& end) {
                double row[16]{};
                write_point(start, row + 1);
                write_point(end, row + 4);
                data.insert(data.end(), row, row + 16);
            };
            if (curve.GetType() == GeomAbs_Line) {
                append_line(curve.Value(first), curve.Value(last));
            } else {
                const GCPnts_UniformDeflection points(curve, 1e-3);
                if (!points.IsDone()) return -1;
                for (int i = 1; i < points.NbPoints(); ++i)
                    append_line(points.Value(i), points.Value(i + 1));
            }
        }
        *records = alloc_copy(data);
        return data.empty() || *records ? static_cast<int32_t>(data.size() / 16) : -1;
    } catch (...) {
        return -1;
    }
}

CAD_API void* cad_occt_clone(void* shape) {
    if (!shape) return nullptr;
    return wrap_shape(*static_cast<TopoDS_Shape*>(shape));
}

CAD_API void cad_occt_free(void* shape) {
    if (shape) {
        delete static_cast<TopoDS_Shape*>(shape);
    }
}

CAD_API int32_t cad_occt_get_mass_props(
    void* shape,
    double* out_volume,
    double* out_cx,
    double* out_cy,
    double* out_cz,
    AABB* out_aabb
) {
    try {
        if (!shape) return 0;
        const TopoDS_Shape& s = *static_cast<TopoDS_Shape*>(shape);
        if (s.IsNull()) return 0;

        GProp_GProps props;
        BRepGProp::VolumeProperties(s, props);
        if (out_volume) *out_volume = props.Mass();
        gp_Pnt c = props.CentreOfMass();
        if (out_cx) *out_cx = c.X();
        if (out_cy) *out_cy = c.Y();
        if (out_cz) *out_cz = c.Z();
        compute_aabb(s, out_aabb);
        return 1;
    } catch (...) {
        return 0;
    }
}

CAD_API int32_t cad_occt_tessellate(
    void* shape,
    float deflection,
    Vec3** out_vertices, int32_t* out_vert_count,
    Vec3** out_normals,
    TriIndices** out_triangles, int32_t* out_tri_count,
    EdgeIndices** out_edges, int32_t* out_edge_count,
    AABB* out_aabb
) {
    try {
        if (!shape) return 0;
        const TopoDS_Shape& s = *static_cast<TopoDS_Shape*>(shape);
        if (s.IsNull()) return 0;

        float defl = deflection > 1e-4f ? deflection : 0.25f;
        BRepMesh_IncrementalMesh mesher(s, defl, Standard_False, 0.5, Standard_True);

        std::vector<Vec3> verts;
        std::vector<Vec3> norms;
        std::vector<TriIndices> tris;
        std::vector<EdgeIndices> edges;

        for (TopExp_Explorer faceExp(s, TopAbs_FACE); faceExp.More(); faceExp.Next()) {
            const TopoDS_Face& face = TopoDS::Face(faceExp.Current());
            TopLoc_Location loc;
            Handle(Poly_Triangulation) tri = BRep_Tool::Triangulation(face, loc);
            if (tri.IsNull() || tri->NbTriangles() == 0) continue;

            const gp_Trsf trsf = loc.Transformation();
            const bool reversed = (face.Orientation() == TopAbs_REVERSED);

            for (Standard_Integer ti = 1; ti <= tri->NbTriangles(); ++ti) {
                Standard_Integer i1, i2, i3;
                tri->Triangle(ti).Get(i1, i2, i3);
                if (reversed) std::swap(i2, i3);

                gp_Pnt p1 = tri->Node(i1).Transformed(trsf);
                gp_Pnt p2 = tri->Node(i2).Transformed(trsf);
                gp_Pnt p3 = tri->Node(i3).Transformed(trsf);

                gp_Vec v1(p1, p2);
                gp_Vec v2(p1, p3);
                gp_Vec n = v1.Crossed(v2);
                double len = n.Magnitude();
                if (len > 1e-12) {
                    n.Scale(1.0 / len);
                } else {
                    n.SetCoord(0.0, 0.0, 1.0);
                }

                int32_t base = static_cast<int32_t>(verts.size());
                verts.push_back({ static_cast<float>(p1.X()), static_cast<float>(p1.Y()), static_cast<float>(p1.Z()) });
                verts.push_back({ static_cast<float>(p2.X()), static_cast<float>(p2.Y()), static_cast<float>(p2.Z()) });
                verts.push_back({ static_cast<float>(p3.X()), static_cast<float>(p3.Y()), static_cast<float>(p3.Z()) });

                Vec3 nf{ static_cast<float>(n.X()), static_cast<float>(n.Y()), static_cast<float>(n.Z()) };
                norms.push_back(nf);
                norms.push_back(nf);
                norms.push_back(nf);

                tris.push_back({ base, base + 1, base + 2 });
            }
        }

        // Extract B-Rep edges for crisp wireframe rendering
        for (TopExp_Explorer edgeExp(s, TopAbs_EDGE); edgeExp.More(); edgeExp.Next()) {
            const TopoDS_Edge& edge = TopoDS::Edge(edgeExp.Current());
            if (BRep_Tool::Degenerated(edge)) continue;

            BRepAdaptor_Curve curve(edge);
            GCPnts_UniformDeflection sampler(curve, defl * 1.5);
            if (!sampler.IsDone() || sampler.NbPoints() < 2) continue;

            int32_t prevIdx = -1;
            for (Standard_Integer pi = 1; pi <= sampler.NbPoints(); ++pi) {
                gp_Pnt p = sampler.Value(pi);
                int32_t idx = static_cast<int32_t>(verts.size());
                verts.push_back({ static_cast<float>(p.X()), static_cast<float>(p.Y()), static_cast<float>(p.Z()) });
                norms.push_back({ 0.f, 0.f, 1.f });
                if (prevIdx >= 0) {
                    edges.push_back({ prevIdx, idx });
                }
                prevIdx = idx;
            }
        }

        compute_aabb(s, out_aabb);

        if (out_vert_count) *out_vert_count = static_cast<int32_t>(verts.size());
        if (out_tri_count) *out_tri_count = static_cast<int32_t>(tris.size());
        if (out_edge_count) *out_edge_count = static_cast<int32_t>(edges.size());
        if (out_vertices) *out_vertices = alloc_copy(verts);
        if (out_normals) *out_normals = alloc_copy(norms);
        if (out_triangles) *out_triangles = alloc_copy(tris);
        if (out_edges) *out_edges = alloc_copy(edges);

        return 1;
    } catch (...) {
        return 0;
    }
}

} // extern "C"
