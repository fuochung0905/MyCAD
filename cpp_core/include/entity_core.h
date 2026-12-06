// -*- coding: utf-8 -*-
#pragma once

// =============================================================================
// Umbrella Header for All Native C++ AutoCAD Entities (ObjectARX Standard)
// Each entity is organized into its own individual .h and .cpp file.
// =============================================================================

#include "entities/entity_types.h"
#include "entities/entity_helpers.h"
#include "entities/occt_bridge.h"

// Base Object & Entity
#include "entities/AcDbObject.h"
#include "entities/AcDbEntity.h"
#include "entities/AcDbCurve.h"

// Group 1: Basic Geometry
#include "entities/AcDbPoint.h"
#include "entities/AcDbLine.h"
#include "entities/AcDbRay.h"
#include "entities/AcDbXline.h"
#include "entities/AcDbCircle.h"
#include "entities/AcDbArc.h"
#include "entities/AcDbEllipse.h"
#include "entities/AcDbSpline.h"
#include "entities/AcDbHelix.h"
#include "entities/AcDbMline.h"

// Group 2: Polyline & Mesh
#include "entities/AcDbPolyline.h"
#include "entities/AcDb2dPolyline.h"
#include "entities/AcDb3dPolyline.h"
#include "entities/AcDbFace.h"
#include "entities/AcDbSubDMesh.h"

// Group 3: 2D Filled Geometry
#include "entities/AcDbHatch.h"
#include "entities/AcDbRegion.h"
#include "entities/AcDbSolid2d.h"
#include "entities/AcDbTrace.h"
#include "entities/AcDbWipeout.h"

// Group 4: 3D Solids, Surfaces & Body
#include "entities/AcDb3dSolid.h"
#include "entities/AcDbBody.h"
#include "entities/AcDbSurface.h"

// Group 5: Annotation & Dimension
#include "entities/AcDbText.h"
#include "entities/AcDbMText.h"
#include "entities/AcDbDimension.h"
#include "entities/AcDbLeader.h"
#include "entities/AcDbMLeader.h"
#include "entities/AcDbFcf.h"

// Group 6: Block & Attribute Reference
#include "entities/AcDbBlockTableRecord.h"
#include "entities/AcDbBlockReference.h"
#include "entities/AcDbMInsertBlock.h"
#include "entities/AcDbAttribute.h"
#include "entities/AcDbAttributeDefinition.h"

// Group 7 & 8: Viewport, Camera, Raster Image & External Underlays
#include "entities/AcDbViewport.h"
#include "entities/AcDbCamera.h"
#include "entities/AcDbRasterImage.h"
#include "entities/AcDbUnderlayReference.h"

// Group 9 & 10: Specialized Objects & Database
#include "entities/AcDbTable.h"
#include "entities/AcDbLight.h"
#include "entities/AcDbDatabase.h"
