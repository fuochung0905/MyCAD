// -*- coding: utf-8 -*-
#include "entities/AcDbObject.h"

namespace MyCAD {

std::vector<std::pair<int, std::string>> AcDbObject::xData(const std::string& regAppName) const {
    std::vector<std::pair<int, std::string>> res;
    if (regAppName.empty()) {
        for (const auto& kv : m_xdata) {
            res.emplace_back(1001, kv.first);
            for (const auto& item : kv.second) res.push_back(item);
        }
    } else {
        auto it = m_xdata.find(regAppName);
        if (it != m_xdata.end()) {
            res.emplace_back(1001, it->first);
            for (const auto& item : it->second) res.push_back(item);
        }
    }
    return res;
}

void AcDbObject::setXData(const std::string& regAppName, const std::vector<std::pair<int, std::string>>& data) {
    if (regAppName.empty()) return;
    m_xdata[regAppName] = data;
}

void AcDbObject::createExtensionDictionary() {
    if (m_extDictionary.empty()) {
        m_extDictionary["ACAD_XREC"] = 0;
    }
}

bool AcDbObject::dxfInFields(const std::vector<std::pair<int, std::string>>& fields) {
    for (const auto& pair : fields) {
        if (pair.first == 5) m_handle = pair.second;
        else if (pair.first == 330) {
            try { m_ownerId = std::stoull(pair.second, nullptr, 16); } catch(...) {}
        }
    }
    return true;
}

std::vector<std::pair<int, std::string>> AcDbObject::dxfOutFields() const {
    std::vector<std::pair<int, std::string>> out;
    if (!m_handle.empty()) out.emplace_back(5, m_handle);
    if (m_ownerId != 0) {
        char buf[32];
        snprintf(buf, sizeof(buf), "%llX", (unsigned long long)m_ownerId);
        out.emplace_back(330, std::string(buf));
    }
    return out;
}

} // namespace MyCAD
