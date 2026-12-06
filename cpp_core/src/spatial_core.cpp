// -*- coding: utf-8 -*-
#include "spatial_core.h"
#include <cmath>
#include <algorithm>
#include <limits>

namespace MyCAD {

bool SpatialCore::RayIntersectsAABB(const Ray3D& ray, const AABB& aabb, float& out_t_min, float& out_t_max) {
    float tmin = -std::numeric_limits<float>::infinity();
    float tmax = std::numeric_limits<float>::infinity();

    const float* orig = &ray.origin.x;
    const float* dir = &ray.direction.x;
    const float* bmin = &aabb.min_pt.x;
    const float* bmax = &aabb.max_pt.x;

    for (int i = 0; i < 3; ++i) {
        if (std::abs(dir[i]) < 1e-8f) {
            // Ray is parallel to slab
            if (orig[i] < bmin[i] || orig[i] > bmax[i]) {
                return false;
            }
        } else {
            float inv_d = 1.0f / dir[i];
            float t1 = (bmin[i] - orig[i]) * inv_d;
            float t2 = (bmax[i] - orig[i]) * inv_d;
            if (t1 > t2) std::swap(t1, t2);
            if (t1 > tmin) tmin = t1;
            if (t2 < tmax) tmax = t2;
            if (tmin > tmax || tmax < 0.0f) {
                return false;
            }
        }
    }

    out_t_min = tmin;
    out_t_max = tmax;
    return true;
}

bool SpatialCore::RayTriangleMollerTrumbore(const Ray3D& ray,
                                           const Vec3& v0, const Vec3& v1, const Vec3& v2,
                                           float& out_t, float& out_u, float& out_v) {
    Vec3 e1 = v1 - v0;
    Vec3 e2 = v2 - v0;
    Vec3 h = ray.direction.cross(e2);
    float a = e1.dot(h);

    if (std::abs(a) < 1e-7f) {
        return false; // Ray is parallel to triangle
    }

    float f = 1.0f / a;
    Vec3 s = ray.origin - v0;
    float u = f * s.dot(h);
    if (u < 0.0f || u > 1.0f) {
        return false;
    }

    Vec3 q = s.cross(e1);
    float v = f * ray.direction.dot(q);
    if (v < 0.0f || (u + v) > 1.0f) {
        return false;
    }

    float t = f * e2.dot(q);
    if (t > 1e-5f) {
        out_t = t;
        out_u = u;
        out_v = v;
        return true;
    }

    return false;
}

HitResult SpatialCore::RaycastMesh(const Ray3D& ray,
                                   const Vec3& obj_pos,
                                   const Vec3* vertices, int vertex_count,
                                   const TriIndices* triangles, int triangle_count,
                                   const AABB& cached_aabb) {
    HitResult res;
    res.hit = 0;
    res.t = std::numeric_limits<float>::infinity();
    res.face_index = -1;
    res.hit_point = Vec3(0, 0, 0);
    res.normal = Vec3(0, 0, 0);

    if (!vertices || !triangles || vertex_count <= 0 || triangle_count <= 0) {
        return res;
    }

    // 1. Ray-AABB coarse test
    AABB world_aabb = cached_aabb;
    world_aabb.min_pt = world_aabb.min_pt + obj_pos;
    world_aabb.max_pt = world_aabb.max_pt + obj_pos;

    // Small epsilon pad on AABB to handle edge hits gracefully
    world_aabb.min_pt.x -= 0.5f; world_aabb.min_pt.y -= 0.5f; world_aabb.min_pt.z -= 0.5f;
    world_aabb.max_pt.x += 0.5f; world_aabb.max_pt.y += 0.5f; world_aabb.max_pt.z += 0.5f;

    float t_min, t_max;
    if (!RayIntersectsAABB(ray, world_aabb, t_min, t_max)) {
        return res;
    }

    // 2. Transform ray into local space of object
    Ray3D local_ray;
    local_ray.origin = ray.origin - obj_pos;
    local_ray.direction = ray.direction;

    float closest_t = std::numeric_limits<float>::infinity();
    int closest_tri = -1;
    Vec3 hit_normal(0, 0, 0);

    for (int t = 0; t < triangle_count; ++t) {
        int32_t i0 = triangles[t].v0;
        int32_t i1 = triangles[t].v1;
        int32_t i2 = triangles[t].v2;

        if (i0 < 0 || i0 >= vertex_count || i1 < 0 || i1 >= vertex_count || i2 < 0 || i2 >= vertex_count) {
            continue;
        }

        const Vec3& v0 = vertices[i0];
        const Vec3& v1 = vertices[i1];
        const Vec3& v2 = vertices[i2];

        float dist, u, v;
        if (RayTriangleMollerTrumbore(local_ray, v0, v1, v2, dist, u, v)) {
            if (dist < closest_t) {
                closest_t = dist;
                closest_tri = t;
                Vec3 e1 = v1 - v0;
                Vec3 e2 = v2 - v0;
                hit_normal = e1.cross(e2).normalized();
            }
        }
    }

    if (closest_tri >= 0) {
        res.hit = 1;
        res.t = closest_t;
        res.face_index = closest_tri;
        res.hit_point = ray.origin + ray.direction * closest_t;
        res.normal = hit_normal;
    }

    return res;
}

void SpatialCore::AccumulateSceneExtents(const AABB* aabbs, int count, AABB& out_scene_extents) {
    if (!aabbs || count <= 0) {
        out_scene_extents.min_pt = Vec3(-10, -10, -10);
        out_scene_extents.max_pt = Vec3(10, 10, 10);
        out_scene_extents.center = Vec3(0, 0, 0);
        out_scene_extents.size = Vec3(20, 20, 20);
        out_scene_extents.radius = 17.32f;
        return;
    }

    Vec3 min_pt = aabbs[0].min_pt;
    Vec3 max_pt = aabbs[0].max_pt;

    for (int i = 1; i < count; ++i) {
        min_pt.x = std::min(min_pt.x, aabbs[i].min_pt.x);
        min_pt.y = std::min(min_pt.y, aabbs[i].min_pt.y);
        min_pt.z = std::min(min_pt.z, aabbs[i].min_pt.z);

        max_pt.x = std::max(max_pt.x, aabbs[i].max_pt.x);
        max_pt.y = std::max(max_pt.y, aabbs[i].max_pt.y);
        max_pt.z = std::max(max_pt.z, aabbs[i].max_pt.z);
    }

    out_scene_extents.min_pt = min_pt;
    out_scene_extents.max_pt = max_pt;
    out_scene_extents.size = max_pt - min_pt;
    out_scene_extents.center = (min_pt + max_pt) * 0.5f;
    out_scene_extents.radius = out_scene_extents.size.length() * 0.5f;
}

} // namespace MyCAD
