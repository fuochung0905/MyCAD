// -*- coding: utf-8 -*-
#pragma once

#include "cad_types.h"

namespace MyCAD {

class SpatialCore {
public:
    static bool RayIntersectsAABB(const Ray3D& ray, const AABB& aabb, float& out_t_min, float& out_t_max);

    static bool RayTriangleMollerTrumbore(const Ray3D& ray,
                                         const Vec3& v0, const Vec3& v1, const Vec3& v2,
                                         float& out_t, float& out_u, float& out_v);

    static HitResult RaycastMesh(const Ray3D& ray,
                                const Vec3& obj_pos,
                                const Vec3* vertices, int vertex_count,
                                const TriIndices* triangles, int triangle_count,
                                const AABB& cached_aabb);

    static void AccumulateSceneExtents(const AABB* aabbs, int count, AABB& out_scene_extents);
};

} // namespace MyCAD
