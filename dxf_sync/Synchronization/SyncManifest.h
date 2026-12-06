#pragma once
#include <string>
#include <vector>
#include <unordered_set>
#include <fstream>
#include <sstream>

namespace MyCAD {
namespace Synchronization {

/**
 * @brief Tracks synchronization manifest to prevent accidental deletions on partial exports.
 */
struct SyncManifest {
    std::string documentId;
    uint32_t revision = 0;
    std::vector<std::string> exportedGuids;

    bool saveToFile(const std::string& path) const {
        std::ofstream ofs(path);
        if (!ofs.is_open()) return false;
        ofs << "DOCUMENT_ID=" << documentId << "\n";
        ofs << "REVISION=" << revision << "\n";
        ofs << "EXPORTED_COUNT=" << exportedGuids.size() << "\n";
        ofs << "BEGIN_GUIDS\n";
        for (const auto& g : exportedGuids) {
            ofs << g << "\n";
        }
        ofs << "END_GUIDS\n";
        return true;
    }

    static bool loadFromFile(const std::string& path, SyncManifest& outManifest) {
        std::ifstream ifs(path);
        if (!ifs.is_open()) return false;
        std::string line;
        bool inGuids = false;
        outManifest.exportedGuids.clear();

        while (std::getline(ifs, line)) {
            // Trim whitespace / carriage return
            while (!line.empty() && (line.back() == '\r' || line.back() == ' ' || line.back() == '\t')) {
                line.pop_back();
            }
            if (line.empty()) continue;

            if (line.rfind("DOCUMENT_ID=", 0) == 0) {
                outManifest.documentId = line.substr(12);
            } else if (line.rfind("REVISION=", 0) == 0) {
                outManifest.revision = static_cast<uint32_t>(std::stoul(line.substr(9)));
            } else if (line == "BEGIN_GUIDS") {
                inGuids = true;
            } else if (line == "END_GUIDS") {
                inGuids = false;
            } else if (inGuids) {
                outManifest.exportedGuids.push_back(line);
            }
        }
        return true;
    }
};

} // namespace Synchronization
} // namespace MyCAD
