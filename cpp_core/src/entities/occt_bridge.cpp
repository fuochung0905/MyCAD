// -*- coding: utf-8 -*-
#include "entities/occt_bridge.h"

namespace MyCAD {

OcctBridge::VolumeFn OcctBridge::volumeHandler = nullptr;
OcctBridge::AreaFn OcctBridge::areaHandler = nullptr;
OcctBridge::CenterOfMassFn OcctBridge::centerOfMassHandler = nullptr;
OcctBridge::BoundingBoxFn OcctBridge::boundingBoxHandler = nullptr;
OcctBridge::TessellateFn OcctBridge::tessellateHandler = nullptr;
OcctBridge::SubshapesFn OcctBridge::subshapesHandler = nullptr;
OcctBridge::FaceCentroidsFn OcctBridge::faceCentroidsHandler = nullptr;

OcctBridge::BooleanFn OcctBridge::booleanHandler = nullptr;
OcctBridge::SliceFn OcctBridge::sliceHandler = nullptr;
OcctBridge::ShellFn OcctBridge::shellHandler = nullptr;
OcctBridge::FilletFn OcctBridge::filletHandler = nullptr;
OcctBridge::ChamferFn OcctBridge::chamferHandler = nullptr;

OcctBridge::SweepFn OcctBridge::sweepHandler = nullptr;
OcctBridge::LoftFn OcctBridge::loftHandler = nullptr;
OcctBridge::ExtrudeFn OcctBridge::extrudeHandler = nullptr;
OcctBridge::RevolveFn OcctBridge::revolveHandler = nullptr;

OcctBridge::ExportFn OcctBridge::exportHandler = nullptr;
OcctBridge::MeshToSolidFn OcctBridge::meshToSolidHandler = nullptr;

} // namespace MyCAD
