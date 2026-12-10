// -*- coding: utf-8 -*-
#pragma once

#include "entities/entity_types.h"
#include <string>
#include <memory>

namespace MyCAD {

class AcRxClass {
public:
    std::string className;
    const AcRxClass* parentClass = nullptr;

    AcRxClass(const std::string& name, const AcRxClass* parent = nullptr)
        : className(name), parentClass(parent) {}

    const char* name() const { return className.c_str(); }

    bool isDerivedFrom(const AcRxClass* other) const {
        if (!other) return false;
        const AcRxClass* cur = this;
        while (cur) {
            if (cur == other || cur->className == other->className) return true;
            cur = cur->parentClass;
        }
        return false;
    }
};

class CAD_API AcRxObject {
public:
    AcRxObject() = default;
    virtual ~AcRxObject() = default;

    static const AcRxClass* desc() {
        static const AcRxClass rx("AcRxObject", nullptr);
        return &rx;
    }

    virtual const AcRxClass* isA() const { return desc(); }

    bool isKindOf(const AcRxClass* aClass) const {
        const AcRxClass* me = isA();
        return me ? me->isDerivedFrom(aClass) : false;
    }

    template <typename T>
    static T* cast(AcRxObject* obj) {
        return dynamic_cast<T*>(obj);
    }

    template <typename T>
    static const T* cast(const AcRxObject* obj) {
        return dynamic_cast<const T*>(obj);
    }

    virtual std::unique_ptr<AcRxObject> rxClone() const { return nullptr; }
    virtual bool copyFrom(const AcRxObject* other) { return other != nullptr; }
};

} // namespace MyCAD
