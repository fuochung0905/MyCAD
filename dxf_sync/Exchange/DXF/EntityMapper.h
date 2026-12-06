#pragma once
#include <memory>
#include "DXFReader.h"
#include "../../Core/CadObject.h"

namespace MyCAD {
namespace Exchange {
namespace DXF {

/**
 * @brief Bidirectional mapper translating between raw DXF entities and high-level CadObject instances.
 */
class EntityMapper {
public:
    static std::shared_ptr<Core::CadObject> fromRawEntity(const RawEntity& raw);
};

} // namespace DXF
} // namespace Exchange
} // namespace MyCAD
