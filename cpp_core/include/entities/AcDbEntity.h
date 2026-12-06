// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbObject.h"
#include <map>
#include <memory>
#include <string>
#include <vector>

namespace MyCAD {

class CAD_API AcDbEntity : public AcDbObject {
public:
    // Retain legacy public fields for full compatibility with existing modules
    uint64_t id = 0;
    std::string handle;
    std::string layer = "0";
    Vec4 color = Vec4(1.0f, 1.0f, 1.0f, 1.0f);
    Vec3 position = Vec3(0.0f, 0.0f, 0.0f);
    bool visible = true;
    float lineWeight = 0.25f;
    std::string lineType = "ByLayer";
    float lineTypeScale = 1.0f;
    float transparency = 0.0f;
    std::string plotStyleNameId = "ByLayer";
    std::string materialId = "ByLayer";
    std::string hyperlink;
    bool highlighted = false;
    uint32_t graphicsRevision = 0;

    AcDbEntity() = default;
    virtual ~AcDbEntity() = default;

    virtual std::string entityType() const = 0;
    virtual std::string dxfType() const = 0;

    virtual AABB boundingBox() const = 0;
    virtual CppMeshData tessellate() const = 0;
    virtual std::unique_ptr<AcDbEntity> clone() const = 0;
    std::unique_ptr<AcDbObject> cloneObject() const override { return clone(); }

    // --- ObjectARX Style Property Accessors ---
    std::string getLayer() const { return layer; }
    void setLayer(const std::string& lyr) { layer = lyr; recordGraphicsModified(); }

    Vec4 getColor() const { return color; }
    void setColor(const Vec4& c) { color = c; recordGraphicsModified(); }

    std::string getLinetype() const { return lineType; }
    void setLinetype(const std::string& lt) { lineType = lt; recordGraphicsModified(); }

    float getLinetypeScale() const { return lineTypeScale; }
    void setLinetypeScale(float s) { lineTypeScale = s; recordGraphicsModified(); }

    float getLineWeight() const { return lineWeight; }
    void setLineWeight(float lw) { lineWeight = lw; recordGraphicsModified(); }

    float getTransparency() const { return transparency; }
    void setTransparency(float t) { transparency = t; recordGraphicsModified(); }

    bool getVisibility() const { return visible; }
    void setVisibility(bool vis) { visible = vis; recordGraphicsModified(); }

    std::string getPlotStyleNameId() const { return plotStyleNameId; }
    void setPlotStyleNameId(const std::string& ps) { plotStyleNameId = ps; }

    std::string getMaterialId() const { return materialId; }
    void setMaterial(const std::string& mat) { materialId = mat; }

    std::string getHyperlink() const { return hyperlink; }
    void setHyperlink(const std::string& url) { hyperlink = url; }

    // --- Transformations ---
    virtual void translate(float dx, float dy, float dz);
    virtual void scale(float sx, float sy, float sz, const Vec3& origin = Vec3(0, 0, 0));
    virtual void rotateZ(float angle_rad, const Vec3& origin = Vec3(0, 0, 0));
    virtual void transformBy(const float matrix16[16]);

    // --- Geometry & Graphics ---
    virtual AABB getGeomExtents() const { return boundingBox(); }
    virtual void highlight(bool hl = true) { highlighted = hl; }
    virtual void unhighlight() { highlighted = false; }
    bool isHighlighted() const { return highlighted; }
    void recordGraphicsModified() { graphicsRevision++; }

    // --- High-level Operations ---
    virtual std::shared_ptr<AcDbEntity> getTransformedCopy(const float matrix16[16]) const {
        auto c = clone();
        if (!c) return nullptr;
        c->transformBy(matrix16);
        return std::shared_ptr<AcDbEntity>(std::move(c));
    }
    virtual std::vector<std::shared_ptr<AcDbEntity>> explode() const;
    virtual std::vector<Vec3> intersectWith(const AcDbEntity& other) const { return intersect(other); }
    virtual std::vector<Vec3> getGripPoints() const;
    virtual void moveGripPointsAt(const std::vector<int>& indices, const Vec3& offset);
    virtual std::vector<Vec3> getOsnapPoints() const { return getGripPoints(); }
    virtual std::vector<std::string> getSubentPathsAtGsMarker(int gsMarker) const;

    // --- ObjectARX Custom Entity sub... Hooks ---
protected:
    virtual bool subWorldDraw() const { return true; }
    virtual void subViewportDraw() const {}
    virtual AABB subGetGeomExtents() const { return boundingBox(); }
    virtual void subTransformBy(const float matrix16[16]) { transformBy(matrix16); }
    virtual std::shared_ptr<AcDbEntity> subGetTransformedCopy(const float matrix16[16]) const { return getTransformedCopy(matrix16); }
    virtual std::vector<Vec3> subGetGripPoints() const { return getGripPoints(); }
    virtual void subMoveGripPointsAt(const std::vector<int>& indices, const Vec3& offset) { moveGripPointsAt(indices, offset); }
    virtual std::vector<Vec3> subGetOsnapPoints() const { return getOsnapPoints(); }
    virtual std::vector<Vec3> subIntersectWith(const AcDbEntity& other) const { return intersectWith(other); }
    virtual std::vector<std::shared_ptr<AcDbEntity>> subExplode() const { return explode(); }
public:

    virtual std::vector<std::pair<int, std::string>> toDxfGroupCodes() const;

    // --- C++ Geometric & OCCT Native APIs ---
    virtual float length() const { return 0.0f; }
    virtual float area() const { return 0.0f; }
    virtual float volume() const { return 0.0f; }
    virtual Vec3 centerOfMass() const { return position; }

    virtual Vec3 pointAt(float t) const { return position; }
    virtual Vec3 tangentAt(float t) const { return Vec3(1, 0, 0); }
    virtual std::pair<Vec3, float> projectPoint(const Vec3& pt) const;
    virtual float distanceTo(const AcDbEntity& other) const;
    virtual std::vector<Vec3> intersect(const AcDbEntity& other) const;
    virtual std::shared_ptr<AcDbEntity> offset2d(float distance) const;
    virtual std::map<std::string, int> subshapes() const;

    virtual bool exportStep(const std::string& filepath) const { return false; }
    virtual bool exportIges(const std::string& filepath) const { return false; }
    virtual bool exportStl(const std::string& filepath, float deflection = 0.1f) const { return false; }
    virtual bool exportBrep(const std::string& filepath) const { return false; }
};

} // namespace MyCAD
