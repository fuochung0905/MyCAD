// -*- coding: utf-8 -*-
#pragma once

#include <cmath>
#include <cstdint>
#include <vector>

#ifdef _WIN32
    #ifdef CAD_EXPORTS
        #define CAD_API __declspec(dllexport)
    #else
        #define CAD_API __declspec(dllimport)
    #endif
#else
    #define CAD_API __attribute__((visibility("default")))
#endif

#pragma pack(push, 1)

struct Vec3 {
    float x, y, z;
    Vec3() : x(0.0f), y(0.0f), z(0.0f) {}
    Vec3(float _x, float _y, float _z) : x(_x), y(_y), z(_z) {}

    inline Vec3 operator+(const Vec3& o) const { return Vec3(x + o.x, y + o.y, z + o.z); }
    inline Vec3 operator-(const Vec3& o) const { return Vec3(x - o.x, y - o.y, z - o.z); }
    inline Vec3 operator-() const { return Vec3(-x, -y, -z); }
    inline Vec3 operator*(float s) const { return Vec3(x * s, y * s, z * s); }
    inline Vec3 operator/(float s) const { return Vec3(x / s, y / s, z / s); }
    inline Vec3& operator+=(const Vec3& o) { x += o.x; y += o.y; z += o.z; return *this; }
    inline Vec3& operator*=(float s) { x *= s; y *= s; z *= s; return *this; }

    inline float dot(const Vec3& o) const { return x * o.x + y * o.y + z * o.z; }
    inline Vec3 cross(const Vec3& o) const {
        return Vec3(
            y * o.z - z * o.y,
            z * o.x - x * o.z,
            x * o.y - y * o.x
        );
    }
    inline float length_sq() const { return x * x + y * y + z * z; }
    inline float length() const { return std::sqrt(length_sq()); }
    inline Vec3 normalized() const {
        float l = length();
        return l > 1e-7f ? (*this) / l : Vec3(0.0f, 0.0f, 0.0f);
    }
};

struct AABB {
    Vec3 min_pt;
    Vec3 max_pt;
    Vec3 center;
    Vec3 size;
    float radius;
};

struct Ray3D {
    Vec3 origin;
    Vec3 direction;
};

struct HitResult {
    int32_t hit;          // 1 if hit, 0 if miss
    float t;              // Ray parameter distance
    int32_t face_index;   // Triangle face index
    Vec3 hit_point;       // World-space intersection position
    Vec3 normal;          // Surface normal at intersection
};

struct EdgeIndices {
    int32_t v0;
    int32_t v1;
};

struct TriIndices {
    int32_t v0;
    int32_t v1;
    int32_t v2;
};

// --- LibreCAD Geometry & Snapping Ports ---

enum CadSnapFlags : uint32_t {
    SNAP_NONE          = 0,
    SNAP_ENDPOINT      = 1 << 0,  // Square marker
    SNAP_MIDPOINT      = 1 << 1,  // Triangle marker
    SNAP_CENTER        = 1 << 2,  // Circle marker
    SNAP_INTERSECTION  = 1 << 3,  // Cross marker
    SNAP_PERPENDICULAR = 1 << 4,  // Right-angle marker
    SNAP_QUADRANT      = 1 << 5,  // Diamond marker
    SNAP_NEAREST       = 1 << 6,  // Hourglass marker
    SNAP_ALL           = 0x7F
};

struct CadSnapResult {
    int32_t snapped;       // 1 if snapped, 0 if none
    uint32_t snap_type;    // Snap flag matched
    Vec3 snap_point;       // World position snapped to
    float distance_sq;     // World-space distance squared
    int32_t entity_id;     // Entity id snapped on
};

struct LineSegment3D {
    Vec3 p1;
    Vec3 p2;
    int32_t entity_id;
};

struct CircleData3D {
    Vec3 center;
    float radius;
    Vec3 normal;
    int32_t entity_id;
};

struct FilletResult {
    int32_t success;
    Vec3 arc_center;
    float radius;
    Vec3 tangent_pt1;
    Vec3 tangent_pt2;
    float start_angle_deg;
    float end_angle_deg;
};

struct ChamferResult {
    int32_t success;
    Vec3 chamfer_pt1;
    Vec3 chamfer_pt2;
};

#pragma pack(pop)
