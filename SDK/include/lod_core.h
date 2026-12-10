// -*- coding: utf-8 -*-
#pragma once

#include "cad_types.h"
#include <vector>

namespace MyCAD {

class LODCore {
public:
    static void ClusterMesh(const Vec3* in_vertices, int in_vert_count,
                            const TriIndices* in_triangles, int in_tri_count,
                            float grid_size,
                            std::vector<Vec3>& out_vertices,
                            std::vector<Vec3>& out_normals,
                            std::vector<TriIndices>& out_triangles,
                            std::vector<EdgeIndices>& out_edges);
};

} // namespace MyCAD
