// -*- coding: utf-8 -*-
#pragma once

#include "entities/AcDbObject.h"
#include <algorithm>
#include <map>
#include <memory>
#include <string>
#include <vector>

namespace MyCAD {

class CAD_API AcDbSymbolTableRecord : public AcDbObject {
public:
    std::string m_name;
    AcDbSymbolTableRecord() = default;
    explicit AcDbSymbolTableRecord(const std::string& name) : m_name(name) {}

    std::string name() const { return m_name; }
    void setName(const std::string& n) { m_name = n; }
};

class CAD_API AcDbLayerTableRecord : public AcDbSymbolTableRecord {
public:
    bool m_isFrozen = false;
    bool m_isOff = false;
    bool m_isLocked = false;
    int m_colorIndex = 7;

    AcDbLayerTableRecord() = default;
    explicit AcDbLayerTableRecord(const std::string& name, int colorIndex = 7)
        : AcDbSymbolTableRecord(name), m_colorIndex(colorIndex) {}

    bool isFrozen() const { return m_isFrozen; }
    void setIsFrozen(bool v) { m_isFrozen = v; }
    bool isOff() const { return m_isOff; }
    void setIsOff(bool v) { m_isOff = v; }
    bool isLocked() const { return m_isLocked; }
    void setIsLocked(bool v) { m_isLocked = v; }
    int color() const { return m_colorIndex; }
    void setColor(int idx) { m_colorIndex = idx; }
};

class CAD_API AcDbLinetypeTableRecord : public AcDbSymbolTableRecord {
public:
    double m_patternLength = 0.0;
    std::vector<double> m_dashes;

    AcDbLinetypeTableRecord() = default;
    explicit AcDbLinetypeTableRecord(const std::string& name) : AcDbSymbolTableRecord(name) {}

    double patternLength() const { return m_patternLength; }
    void setPatternLength(double len) { m_patternLength = len; }
    int numDashes() const { return static_cast<int>(m_dashes.size()); }
    void setNumDashes(int count) { m_dashes.resize(std::max(0, count), 0.0); }
    double dashLengthAt(int index) const { return (index >= 0 && index < numDashes()) ? m_dashes[index] : 0.0; }
    void setDashLengthAt(int index, double val) { if (index >= 0 && index < numDashes()) m_dashes[index] = val; }
};

class CAD_API AcDbTextStyleTableRecord : public AcDbSymbolTableRecord {
public:
    std::string m_fileName = "txt.shx";
    std::string m_bigFontFileName;
    double m_textSize = 0.0;
    double m_xScale = 1.0;
    double m_obliquingAngle = 0.0;

    AcDbTextStyleTableRecord() = default;
    explicit AcDbTextStyleTableRecord(const std::string& name) : AcDbSymbolTableRecord(name) {}

    std::string fileName() const { return m_fileName; }
    void setFileName(const std::string& f) { m_fileName = f; }
    std::string bigFontFileName() const { return m_bigFontFileName; }
    void setBigFontFileName(const std::string& f) { m_bigFontFileName = f; }
    double textSize() const { return m_textSize; }
    void setTextSize(double s) { m_textSize = s; }
    double xScale() const { return m_xScale; }
    void setXScale(double s) { m_xScale = s; }
    double obliquingAngle() const { return m_obliquingAngle; }
    void setObliquingAngle(double a) { m_obliquingAngle = a; }
};

class CAD_API AcDbDimStyleTableRecord : public AcDbSymbolTableRecord {
public:
    double m_dimtxt = 2.5;
    double m_dimasz = 2.5;
    double m_dimscale = 1.0;

    AcDbDimStyleTableRecord() = default;
    explicit AcDbDimStyleTableRecord(const std::string& name) : AcDbSymbolTableRecord(name) {}

    double dimtxt() const { return m_dimtxt; }
    void setDimtxt(double v) { m_dimtxt = v; }
    double dimasz() const { return m_dimasz; }
    void setDimasz(double v) { m_dimasz = v; }
    double dimscale() const { return m_dimscale; }
    void setDimscale(double v) { m_dimscale = v; }
};

class CAD_API AcDbRegAppTableRecord : public AcDbSymbolTableRecord {
public:
    AcDbRegAppTableRecord() = default;
    explicit AcDbRegAppTableRecord(const std::string& name) : AcDbSymbolTableRecord(name) {}
};

class CAD_API AcDbViewTableRecord : public AcDbSymbolTableRecord {
public:
    Vec3 m_target = Vec3(0, 0, 0);
    Vec3 m_viewDirection = Vec3(1, -1, 1);
    double m_height = 100.0;
    double m_width = 150.0;
    double m_viewTwist = 0.0;

    AcDbViewTableRecord() = default;
    explicit AcDbViewTableRecord(const std::string& name) : AcDbSymbolTableRecord(name) {}

    Vec3 target() const { return m_target; }
    void setTarget(const Vec3& t) { m_target = t; }
    Vec3 viewDirection() const { return m_viewDirection; }
    void setViewDirection(const Vec3& d) { m_viewDirection = d; }
    double height() const { return m_height; }
    void setHeight(double h) { m_height = h; }
    double width() const { return m_width; }
    void setWidth(double w) { m_width = w; }
    double viewTwist() const { return m_viewTwist; }
    void setViewTwist(double a) { m_viewTwist = a; }
};

class CAD_API AcDbViewportTableRecord : public AcDbSymbolTableRecord {
public:
    Vec3 m_centerPoint = Vec3(0, 0, 0);
    Vec3 m_viewTarget = Vec3(0, 0, 0);
    Vec3 m_viewDirection = Vec3(0, 0, 1);
    double m_height = 100.0;
    double m_width = 150.0;

    AcDbViewportTableRecord() = default;
    explicit AcDbViewportTableRecord(const std::string& name) : AcDbSymbolTableRecord(name) {}
};

template <typename TRecord>
class AcDbSymbolTable : public AcDbObject {
public:
    std::map<std::string, std::shared_ptr<TRecord>> m_records;

    bool has(const std::string& name) const {
        return m_records.find(name) != m_records.end();
    }

    std::shared_ptr<TRecord> getAt(const std::string& name) const {
        auto it = m_records.find(name);
        return (it != m_records.end()) ? it->second : nullptr;
    }

    bool add(std::shared_ptr<TRecord> record) {
        if (!record || record->name().empty()) return false;
        m_records[record->name()] = std::move(record);
        return true;
    }
};

using AcDbLayerTable = AcDbSymbolTable<AcDbLayerTableRecord>;
using AcDbLinetypeTable = AcDbSymbolTable<AcDbLinetypeTableRecord>;
using AcDbTextStyleTable = AcDbSymbolTable<AcDbTextStyleTableRecord>;
using AcDbDimStyleTable = AcDbSymbolTable<AcDbDimStyleTableRecord>;
using AcDbRegAppTable = AcDbSymbolTable<AcDbRegAppTableRecord>;
using AcDbViewTable = AcDbSymbolTable<AcDbViewTableRecord>;
using AcDbViewportTable = AcDbSymbolTable<AcDbViewportTableRecord>;

class CAD_API AcDbDictionary : public AcDbObject {
public:
    std::map<std::string, std::shared_ptr<AcDbObject>> m_entries;

    bool has(const std::string& key) const { return m_entries.find(key) != m_entries.end(); }
    std::shared_ptr<AcDbObject> getAt(const std::string& key) const {
        auto it = m_entries.find(key);
        return (it != m_entries.end()) ? it->second : nullptr;
    }
    bool setAt(const std::string& key, std::shared_ptr<AcDbObject> obj) {
        if (key.empty() || !obj) return false;
        m_entries[key] = std::move(obj);
        return true;
    }
    bool remove(const std::string& key) { return m_entries.erase(key) > 0; }
};

class CAD_API AcDbXrecord : public AcDbObject {
public:
    std::vector<std::pair<int, std::string>> m_rbChain;

    const std::vector<std::pair<int, std::string>>& rbChain() const { return m_rbChain; }
    void setFromRbChain(const std::vector<std::pair<int, std::string>>& chain) { m_rbChain = chain; }
};

class CAD_API AcDbGroup : public AcDbObject {
public:
    std::string m_name;
    std::vector<uint64_t> m_entityIds;

    AcDbGroup() = default;
    explicit AcDbGroup(const std::string& name) : m_name(name) {}

    void append(uint64_t entityId) {
        if (!has(entityId)) m_entityIds.push_back(entityId);
    }
    bool remove(uint64_t entityId) {
        auto it = std::find(m_entityIds.begin(), m_entityIds.end(), entityId);
        if (it == m_entityIds.end()) return false;
        m_entityIds.erase(it);
        return true;
    }
    bool has(uint64_t entityId) const {
        return std::find(m_entityIds.begin(), m_entityIds.end(), entityId) != m_entityIds.end();
    }
    const std::vector<uint64_t>& allEntityIds() const { return m_entityIds; }
};

} // namespace MyCAD
