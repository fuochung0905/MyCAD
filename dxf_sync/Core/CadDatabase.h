#pragma once
#include <unordered_map>
#include <vector>
#include <string>
#include <memory>
#include "CadObject.h"
#include "Layer/CadLayer.h"
#include "../Synchronization/ObjectIdentity.h"

namespace MyCAD {
namespace Core {

/**
 * @brief Thread-safe in-memory database of CAD entities and layers indexed by GUID and AutoCAD handle.
 */
class CadDatabase {
public:
    CadDatabase() {
        // Ensure default layer 0 is always present
        auto layer0 = std::make_shared<CadLayer>("0", 7, "Continuous");
        _layers["0"] = layer0;
    }

    bool addObject(const std::shared_ptr<CadObject>& obj) {
        if (!obj) return false;
        if (obj->guid.empty()) {
            obj->guid = Synchronization::ObjectIdentity::generateGuid();
        }
        _objects[obj->guid] = obj;
        if (!obj->handle.empty()) {
            _handleToGuid[obj->handle] = obj->guid;
        }
        return true;
    }

    bool updateObject(const std::shared_ptr<CadObject>& obj) {
        if (!obj || obj->guid.empty()) return false;
        auto it = _objects.find(obj->guid);
        if (it == _objects.end()) return false;

        // If handle changed, update reverse mapping
        if (!it->second->handle.empty() && it->second->handle != obj->handle) {
            _handleToGuid.erase(it->second->handle);
        }
        if (!obj->handle.empty()) {
            _handleToGuid[obj->handle] = obj->guid;
        }

        it->second = obj;
        return true;
    }

    bool removeObject(const std::string& guid) {
        auto it = _objects.find(guid);
        if (it == _objects.end()) return false;
        if (!it->second->handle.empty()) {
            _handleToGuid.erase(it->second->handle);
        }
        _objects.erase(it);
        return true;
    }

    std::shared_ptr<CadObject> findByGuid(const std::string& guid) const {
        auto it = _objects.find(guid);
        if (it != _objects.end()) return it->second;
        return nullptr;
    }

    std::shared_ptr<CadObject> findByHandle(const std::string& handle) const {
        auto itH = _handleToGuid.find(handle);
        if (itH != _handleToGuid.end()) {
            return findByGuid(itH->second);
        }
        return nullptr;
    }

    bool containsGuid(const std::string& guid) const {
        return _objects.find(guid) != _objects.end();
    }

    std::vector<std::shared_ptr<CadObject>> getAllObjects() const {
        std::vector<std::shared_ptr<CadObject>> res;
        res.reserve(_objects.size());
        for (const auto& kv : _objects) {
            res.push_back(kv.second);
        }
        return res;
    }

    std::vector<std::string> getAllGuids() const {
        std::vector<std::string> res;
        res.reserve(_objects.size());
        for (const auto& kv : _objects) {
            res.push_back(kv.first);
        }
        return res;
    }

    void addOrUpdateLayer(const std::shared_ptr<CadLayer>& layer) {
        if (layer && !layer->name.empty()) {
            _layers[layer->name] = layer;
        }
    }

    std::shared_ptr<CadLayer> getLayer(const std::string& name) const {
        auto it = _layers.find(name);
        if (it != _layers.end()) return it->second;
        return nullptr;
    }

    std::vector<std::shared_ptr<CadLayer>> getAllLayers() const {
        std::vector<std::shared_ptr<CadLayer>> res;
        res.reserve(_layers.size());
        for (const auto& kv : _layers) {
            res.push_back(kv.second);
        }
        return res;
    }

    void computeExtents(Point3D& outMin, Point3D& outMax) const {
        if (_objects.empty()) {
            outMin = Point3D(0.0, 0.0, 0.0);
            outMax = Point3D(100.0, 100.0, 0.0);
            return;
        }

        bool first = true;
        for (const auto& kv : _objects) {
            Point3D oMin, oMax;
            kv.second->getBounds(oMin, oMax);
            if (first) {
                outMin = oMin;
                outMax = oMax;
                first = false;
            } else {
                outMin.x = std::min(outMin.x, oMin.x);
                outMin.y = std::min(outMin.y, oMin.y);
                outMin.z = std::min(outMin.z, oMin.z);
                outMax.x = std::max(outMax.x, oMax.x);
                outMax.y = std::max(outMax.y, oMax.y);
                outMax.z = std::max(outMax.z, oMax.z);
            }
        }
    }

    size_t objectCount() const { return _objects.size(); }
    size_t layerCount() const { return _layers.size(); }

    void clear() {
        _objects.clear();
        _handleToGuid.clear();
        _layers.clear();
        _layers["0"] = std::make_shared<CadLayer>("0", 7, "Continuous");
    }

private:
    std::unordered_map<std::string, std::shared_ptr<CadObject>> _objects;
    std::unordered_map<std::string, std::string> _handleToGuid;
    std::unordered_map<std::string, std::shared_ptr<CadLayer>> _layers;
};

} // namespace Core
} // namespace MyCAD
