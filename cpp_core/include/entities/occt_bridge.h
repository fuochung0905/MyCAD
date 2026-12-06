// -*- coding: utf-8 -*-
#pragma once

#include "entities/entity_types.h"
#include <functional>
#include <memory>
#include <string>
#include <vector>
#include <map>

namespace MyCAD {

class AcDbEntity;
class AcDb3dSolid;
class AcDbSubDMesh;

class CAD_API OcctBridge {
public:
    // --- OCCT 3D Solid Geometry & Physical Properties ---
    using VolumeFn = std::function<float(const AcDb3dSolid&)>;
    using AreaFn = std::function<float(const AcDb3dSolid&)>;
    using CenterOfMassFn = std::function<Vec3(const AcDb3dSolid&)>;
    using BoundingBoxFn = std::function<AABB(const AcDb3dSolid&)>;
    using TessellateFn = std::function<CppMeshData(const AcDb3dSolid&, float)>;
    using SubshapesFn = std::function<std::map<std::string, int>(const AcDb3dSolid&)>;
    using FaceCentroidsFn = std::function<std::vector<Vec3>(const AcDb3dSolid&)>;

    // --- OCCT 3D Modeling & Feature Operations ---
    using BooleanFn = std::function<std::shared_ptr<AcDb3dSolid>(const AcDb3dSolid&, const AcDb3dSolid&, const std::string&)>;
    using SliceFn = std::function<std::vector<std::shared_ptr<AcDb3dSolid>>(const AcDb3dSolid&, const Vec3&, const Vec3&)>;
    using ShellFn = std::function<std::shared_ptr<AcDb3dSolid>(const AcDb3dSolid&, float, const std::vector<int>&)>;
    using FilletFn = std::function<std::shared_ptr<AcDb3dSolid>(const AcDb3dSolid&, float, const std::vector<int>&)>;
    using ChamferFn = std::function<std::shared_ptr<AcDb3dSolid>(const AcDb3dSolid&, float, const std::vector<int>&)>;

    // --- OCCT 3D Generative Modeling (Sweep, Loft, Extrude, Revolve) ---
    using SweepFn = std::function<std::shared_ptr<AcDb3dSolid>(const AcDbEntity&, const AcDbEntity&)>;
    using LoftFn = std::function<std::shared_ptr<AcDb3dSolid>(const std::vector<std::shared_ptr<AcDbEntity>>&, bool, bool)>;
    using ExtrudeFn = std::function<std::shared_ptr<AcDb3dSolid>(const AcDbEntity&, const Vec3&)>;
    using RevolveFn = std::function<std::shared_ptr<AcDb3dSolid>(const AcDbEntity&, const Vec3&, const Vec3&, float)>;

    // --- OCCT Exchange & Reverse Engineering ---
    using ExportFn = std::function<bool(const AcDb3dSolid&, const std::string&, const std::string&)>;
    using MeshToSolidFn = std::function<std::shared_ptr<AcDb3dSolid>(const AcDbSubDMesh&, float)>;

    // Static Handler Instances
    static VolumeFn volumeHandler;
    static AreaFn areaHandler;
    static CenterOfMassFn centerOfMassHandler;
    static BoundingBoxFn boundingBoxHandler;
    static TessellateFn tessellateHandler;
    static SubshapesFn subshapesHandler;
    static FaceCentroidsFn faceCentroidsHandler;

    static BooleanFn booleanHandler;
    static SliceFn sliceHandler;
    static ShellFn shellHandler;
    static FilletFn filletHandler;
    static ChamferFn chamferHandler;

    static SweepFn sweepHandler;
    static LoftFn loftHandler;
    static ExtrudeFn extrudeHandler;
    static RevolveFn revolveHandler;

    static ExportFn exportHandler;
    static MeshToSolidFn meshToSolidHandler;
};

} // namespace MyCAD
