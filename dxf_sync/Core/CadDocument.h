#pragma once
#include <string>
#include <unordered_map>
#include "CadDatabase.h"

namespace MyCAD {
namespace Core {

/**
 * @brief Represents an active CAD document holding an object database, revision metadata, and header variables.
 */
class CadDocument {
public:
    std::string documentId = "DOC-MYCAD-001";
    uint32_t revision = 1;
    std::string filepath;
    std::string title = "Drawing1";
    CadDatabase database;
    std::unordered_map<std::string, std::string> headerVars;

    CadDocument() = default;
    explicit CadDocument(const std::string& docId, uint32_t rev = 1)
        : documentId(docId), revision(rev) {}

    void incrementRevision() {
        ++revision;
    }
};

} // namespace Core
} // namespace MyCAD
