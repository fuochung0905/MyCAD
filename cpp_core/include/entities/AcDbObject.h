// -*- coding: utf-8 -*-
#pragma once

#include "entities/entity_types.h"
#include "entities/AcRxObject.h"
#include <algorithm>
#include <string>
#include <vector>
#include <map>
#include <memory>

namespace MyCAD {

class CAD_API AcDbObject : public AcRxObject {
public:
    uint64_t m_objectId = 0;
    std::string m_handle;
    uint64_t m_ownerId = 0;
    void* m_database = nullptr;
    bool m_isErased = false;
    bool m_isWriteEnabled = true;
    bool m_isReadEnabled = true;
    bool m_isNotifyEnabled = false;
    bool m_isNewObject = true;
    std::vector<uint64_t> m_persistentReactors;

    // Extended Data (XData): AppName -> list of (group_code, value)
    std::map<std::string, std::vector<std::pair<int, std::string>>> m_xdata;

    // Extension Dictionary: EntryName -> ObjectId
    std::map<std::string, uint64_t> m_extDictionary;

    AcDbObject() = default;
    virtual ~AcDbObject() = default;

    static const AcRxClass* desc() {
        static const AcRxClass rx("AcDbObject", AcRxObject::desc());
        return &rx;
    }
    const AcRxClass* isA() const override { return desc(); }

    // Identification
    uint64_t objectId() const { return m_objectId; }
    void setObjectId(uint64_t id) { m_objectId = id; }
    std::string handle() const { return m_handle; }
    void setHandle(const std::string& h) { m_handle = h; }

    // Owner / Database
    uint64_t ownerId() const { return m_ownerId; }
    void setOwnerId(uint64_t oId) { m_ownerId = oId; }
    void* database() const { return m_database; }
    void setDatabase(void* db) { m_database = db; }

    // State & Lifecycle
    bool isErased() const { return m_isErased; }
    void erase(bool eraseIt = true) { m_isErased = eraseIt; }
    bool isReadEnabled() const { return m_isReadEnabled; }
    bool isWriteEnabled() const { return m_isWriteEnabled; }
    bool isNotifyEnabled() const { return m_isNotifyEnabled; }
    bool isNewObject() const { return m_isNewObject; }
    void setWriteEnabled(bool enable) { m_isWriteEnabled = enable; }
    bool upgradeOpen() { m_isWriteEnabled = true; return true; }
    bool downgradeOpen() { m_isWriteEnabled = false; return true; }
    virtual void close() { m_isNewObject = false; }
    virtual void goodbye() {}

    // Persistent Reactors
    void addPersistentReactor(uint64_t reactorId) { m_persistentReactors.push_back(reactorId); }
    void removePersistentReactor(uint64_t reactorId) {
        m_persistentReactors.erase(
            std::remove(m_persistentReactors.begin(), m_persistentReactors.end(), reactorId),
            m_persistentReactors.end());
    }
    const std::vector<uint64_t>& persistentReactorIds() const { return m_persistentReactors; }

    // Clone
    virtual std::unique_ptr<AcDbObject> cloneObject() const { return nullptr; }
    virtual std::unique_ptr<AcDbObject> deepClone() const { return cloneObject(); }
    virtual std::unique_ptr<AcDbObject> wblockClone() const { return cloneObject(); }

    // XData
    std::vector<std::pair<int, std::string>> xData(const std::string& regAppName = "") const;
    void setXData(const std::string& regAppName, const std::vector<std::pair<int, std::string>>& data);

    // Extension Dictionary
    bool hasExtensionDictionary() const { return !m_extDictionary.empty(); }
    std::map<std::string, uint64_t> extensionDictionary() const { return m_extDictionary; }
    void createExtensionDictionary();
    void releaseExtensionDictionary() { m_extDictionary.clear(); }

    // Filing / Serialization
    virtual bool dwgInFields(const std::vector<uint8_t>& data) { return true; }
    virtual std::vector<uint8_t> dwgOutFields() const { return {}; }
    virtual bool dxfInFields(const std::vector<std::pair<int, std::string>>& fields);
    virtual std::vector<std::pair<int, std::string>> dxfOutFields() const;

    // Audit
    virtual bool audit() const { return !m_handle.empty() || m_objectId > 0; }
};

} // namespace MyCAD
