#include "DXFReader.h"
#include <algorithm>

namespace MyCAD {
namespace Exchange {
namespace DXF {

void DXFReader::trim(std::string& s) {
    while (!s.empty() && (s.back() == '\r' || s.back() == '\n' || s.back() == ' ' || s.back() == '\t')) {
        s.pop_back();
    }
    size_t start = 0;
    while (start < s.size() && (s[start] == ' ' || s[start] == '\t')) {
        ++start;
    }
    if (start > 0) {
        s = s.substr(start);
    }
}

bool DXFReader::parseFile(const std::string& filepath) {
    std::ifstream ifs(filepath);
    if (!ifs.is_open()) return false;

    layers.clear();
    entities.clear();
    headerVars.clear();

    std::string lineCode, lineVal;
    std::string currentSection;
    std::string currentTable;
    std::string currentAppId;

    RawEntity curEntity;
    bool inEntity = false;

    RawLayer curLayer;
    bool inLayer = false;

    auto finishEntity = [&]() {
        if (inEntity && !curEntity.type.empty() && curEntity.type != "ENDSEC") {
            entities.push_back(curEntity);
        }
        curEntity = RawEntity();
        inEntity = false;
        currentAppId.clear();
    };

    auto finishLayer = [&]() {
        if (inLayer && !curLayer.name.empty()) {
            layers.push_back(curLayer);
        }
        curLayer = RawLayer();
        inLayer = false;
    };

    while (std::getline(ifs, lineCode)) {
        if (!std::getline(ifs, lineVal)) break;

        trim(lineCode);
        trim(lineVal);
        if (lineCode.empty()) continue;

        int code = 0;
        try {
            code = std::stoi(lineCode);
        } catch (...) {
            continue;
        }

        // Section navigation
        if (code == 0) {
            if (lineVal == "SECTION") {
                finishEntity();
                finishLayer();
                currentSection = "";
                continue;
            } else if (lineVal == "ENDSEC") {
                finishEntity();
                finishLayer();
                currentSection = "";
                currentTable = "";
                continue;
            } else if (lineVal == "EOF") {
                finishEntity();
                finishLayer();
                break;
            }
        }

        if (code == 2 && currentSection.empty()) {
            currentSection = lineVal;
            continue;
        }

        // 1. Process HEADER section
        if (currentSection == "HEADER") {
            static std::string lastVarName;
            if (code == 9) {
                lastVarName = lineVal;
            } else if (!lastVarName.empty()) {
                headerVars[lastVarName] = lineVal;
            }
            continue;
        }

        // 2. Process TABLES section
        if (currentSection == "TABLES") {
            if (code == 0 && lineVal == "TABLE") {
                finishLayer();
                currentTable = "";
                continue;
            } else if (code == 2 && currentTable.empty()) {
                currentTable = lineVal;
                continue;
            } else if (code == 0 && lineVal == "ENDTAB") {
                finishLayer();
                currentTable = "";
                continue;
            }

            if (currentTable == "LAYER") {
                if (code == 0 && lineVal == "LAYER") {
                    finishLayer();
                    inLayer = true;
                    continue;
                }
                if (inLayer) {
                    if (code == 2) curLayer.name = lineVal;
                    else if (code == 62) curLayer.color = std::stoi(lineVal);
                    else if (code == 420) curLayer.trueColor = std::stoi(lineVal);
                    else if (code == 6) curLayer.linetype = lineVal;
                    else if (code == 70) curLayer.flags = std::stoi(lineVal);
                }
            }
            continue;
        }

        // 3. Process ENTITIES section
        if (currentSection == "ENTITIES") {
            if (code == 0) {
                finishEntity();
                curEntity.type = lineVal;
                inEntity = true;
                continue;
            }

            if (inEntity) {
                // XData codes (>= 1000)
                if (code >= 1000) {
                    if (code == 1001) {
                        currentAppId = lineVal;
                    } else if (!currentAppId.empty()) {
                        curEntity.xdata[currentAppId].push_back({code, lineVal});
                    }
                } else {
                    // Standard DXF entity group codes
                    if (code == 5) curEntity.handle = lineVal;
                    else if (code == 8) curEntity.layer = lineVal;
                    else if (code == 62) {
                        try { curEntity.color = std::stoi(lineVal); } catch (...) {}
                    }
                    else if (code == 420) {
                        try { curEntity.trueColor = std::stoi(lineVal); } catch (...) {}
                    }
                    else if (code == 6) curEntity.linetype = lineVal;

                    curEntity.groups.push_back({code, lineVal});
                }
            }
        }
    }

    finishEntity();
    finishLayer();
    return true;
}

} // namespace DXF
} // namespace Exchange
} // namespace MyCAD
